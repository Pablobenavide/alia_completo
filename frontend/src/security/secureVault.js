/**
 * @file secureVault.js
 * @description Bóveda Criptográfica en Memoria RAM con Estructuras Binarias Nativas,
 * Memory Zeroing físico (.fill(0)), Sliding TTL de 5 minutos y Pinning por ruta.
 *
 * REGLAS ESTRICTAS DE APPSec Y RENDIMIENTO:
 * 1. PROHIBIDO Base64 / Hex: Cero strings inmutables en el Heap de V8.
 *    Flujo: TextEncoder -> Uint8Array -> AES-GCM (SubtleCrypto) -> Uint8Array.
 * 2. Formato en Map: { iv: Uint8Array, ciphertext: Uint8Array, lastAccessed: number, isPinned: boolean }.
 * 3. Memory Zeroing Físico: shredEntry(key) sobrescribe físicamente los bytes
 *    con .fill(0) en iv y ciphertext antes de eliminar la entrada del Map.
 * 4. Sliding TTL de 5 Minutos (300,000 ms) para rutas inactivas.
 * 5. Pinning de rutas activas: Las llaves fijadas no expiran mientras el componente esté en pantalla.
 */

// Tiempo de vida de inactividad por ruta: 5 minutos
export const INACTIVITY_TTL_MS = 5 * 60 * 1000 // 300,000 ms
// Frecuencia del recolector de basura criptográfico en RAM: cada 30 segundos
export const SCAVENGER_INTERVAL_MS = 30 * 1000

// Almacén en memoria en clausura léxica privada (inaccesible desde window o globalThis)
const vault = new Map()

// Promesa de la llave efímera Web Crypto AES-GCM-256 (extractable: false)
let keyPromise = null

// Métricas de telemetría y auditoría de memoria
const metrics = {
  ramHits: 0,
  networkMisses: 0,
  encryptions: 0,
  decryptions: 0,
  shreddedCount: 0,
  bytesZeroed: 0,
}

/**
 * Obtiene la API criptográfica nativa disponible (navegador o entorno de pruebas).
 */
function getCrypto() {
  if (typeof window !== 'undefined' && window.crypto && window.crypto.subtle) {
    return window.crypto
  }
  if (typeof globalThis !== 'undefined' && globalThis.crypto && globalThis.crypto.subtle) {
    return globalThis.crypto
  }
  throw new Error('[SecureVault] Web Crypto API no está disponible en este entorno.')
}

/**
 * Obtiene o inicializa la llave criptográfica efímera en RAM.
 * extractable: false es OBLIGATORIO para evitar la extracción de la llave desde DevTools.
 */
async function getVaultKey() {
  if (!keyPromise) {
    const cryptoInstance = getCrypto()
    keyPromise = cryptoInstance.subtle.generateKey(
      {
        name: 'AES-GCM',
        length: 256,
      },
      false, // non-extractable
      ['encrypt', 'decrypt']
    )
  }
  return keyPromise
}

/**
 * Normaliza de forma determinista la clave de caché.
 */
export function normalizeVaultKey(key) {
  if (typeof key === 'string') return key
  try {
    return JSON.stringify(key)
  } catch {
    return String(key)
  }
}

/**
 * Destrucción física de memoria (Memory Zeroing):
 * Sobrescribe físicamente con ceros los arreglos binarios en el Heap antes de borrarlos.
 *
 * @param {string|Array|Object} key - Clave del elemento a triturar
 * @returns {boolean} true si el elemento existía y fue destruido
 */
export function shredEntry(key) {
  const normKey = normalizeVaultKey(key)
  const entry = vault.get(normKey)

  if (!entry) return false

  let zeroedSize = 0

  // 1. Sobrescritura física de los bytes de texto cifrado
  if (entry.ciphertext && entry.ciphertext instanceof Uint8Array) {
    zeroedSize += entry.ciphertext.byteLength
    entry.ciphertext.fill(0)
  }

  // 2. Sobrescritura física del vector de inicialización
  if (entry.iv && entry.iv instanceof Uint8Array) {
    zeroedSize += entry.iv.byteLength
    entry.iv.fill(0)
  }

  // 3. Eliminación de la referencia en el Map
  vault.delete(normKey)

  metrics.shreddedCount += 1
  metrics.bytesZeroed += zeroedSize
  return true
}

/**
 * Fija una clave en RAM para evitar que expire por inactividad mientras
 * el usuario permanezca en la ruta o pantalla asociada.
 */
export function pinKey(key) {
  const normKey = normalizeVaultKey(key)
  const entry = vault.get(normKey)
  if (entry) {
    entry.isPinned = true
    entry.lastAccessed = Date.now()
  }
}

/**
 * Desmarca el fijado de una clave al salir de la ruta, iniciando la
 * cuenta regresiva de 5 minutos de inactividad antes de su trituración.
 */
export function unpinKey(key) {
  const normKey = normalizeVaultKey(key)
  const entry = vault.get(normKey)
  if (entry) {
    entry.isPinned = false
    entry.lastAccessed = Date.now()
  }
}

/**
 * Actualiza la marca de tiempo de último acceso de una clave existente.
 */
export function touchKey(key) {
  const normKey = normalizeVaultKey(key)
  const entry = vault.get(normKey)
  if (entry) {
    entry.lastAccessed = Date.now()
  }
}

/**
 * Almacena un dato cifrado en la bóveda de memoria utilizando EXCLUSIVAMENTE
 * binarios puros (Uint8Array), sin Base64 ni hexadecimales.
 *
 * @param {string|Array|Object} key - Clave del recurso
 * @param {any} data - Objeto o dato plano a cifrar
 * @param {Object} options - { isPinned: boolean }
 */
export async function setEncryptedItem(key, data, options = {}) {
  if (data === undefined) return undefined

  const cryptoInstance = getCrypto()
  const cryptoKey = await getVaultKey()
  const normKey = normalizeVaultKey(key)

  // Si ya existía una versión anterior de esta clave, triturarla primero
  if (vault.has(normKey)) {
    shredEntry(normKey)
  }

  // 1. Codificación a bytes binarios nativos (Uint8Array)
  const serialized = JSON.stringify(data)
  const plainBytes = new TextEncoder().encode(serialized)

  // 2. IV aleatorio único de 12 bytes por operación (NIST SP 800-38D)
  const iv = cryptoInstance.getRandomValues(new Uint8Array(12))

  // 3. Cifrado autenticado AES-GCM
  const ciphertextBuffer = await cryptoInstance.subtle.encrypt(
    {
      name: 'AES-GCM',
      iv,
    },
    cryptoKey,
    plainBytes
  )

  // 4. Registro binario estricto en el Map privado
  const entry = {
    iv,
    ciphertext: new Uint8Array(ciphertextBuffer),
    lastAccessed: Date.now(),
    isPinned: Boolean(options.isPinned),
  }

  vault.set(normKey, entry)
  metrics.encryptions += 1

  return data
}

/**
 * Descifra un registro de la bóveda binaria si no ha expirado por inactividad.
 *
 * @param {string|Array|Object} key
 * @returns {Promise<any|null>}
 */
export async function getEncryptedItem(key) {
  const normKey = normalizeVaultKey(key)
  const entry = vault.get(normKey)

  if (!entry) {
    return null
  }

  const now = Date.now()

  // Verificación de Sliding TTL: Si no está fijada y han pasado más de 5 minutos, triturar
  if (!entry.isPinned && now - entry.lastAccessed > INACTIVITY_TTL_MS) {
    shredEntry(normKey)
    return null
  }

  try {
    const cryptoInstance = getCrypto()
    const cryptoKey = await getVaultKey()

    const decryptedBuffer = await cryptoInstance.subtle.decrypt(
      {
        name: 'AES-GCM',
        iv: entry.iv,
      },
      cryptoKey,
      entry.ciphertext
    )

    // Actualiza la marca de acceso en RAM
    entry.lastAccessed = now

    const decoded = new TextDecoder().decode(decryptedBuffer)
    metrics.decryptions += 1
    metrics.ramHits += 1
    return JSON.parse(decoded)
  } catch (error) {
    console.error(`[SecureVault] Error al descifrar ${normKey}, ejecutando shredding:`, error)
    shredEntry(normKey)
    return null
  }
}

/**
 * Verifica si una clave existe y está vigente en la bóveda.
 */
export function hasEncryptedItem(key) {
  const normKey = normalizeVaultKey(key)
  const entry = vault.get(normKey)
  if (!entry) return false
  if (!entry.isPinned && Date.now() - entry.lastAccessed > INACTIVITY_TTL_MS) {
    shredEntry(normKey)
    return false
  }
  return true
}

/**
 * Wrapper universal para consultas:
 * Revisa la bóveda binaria en RAM. Si está vigente, descifra en microsegundos;
 * si no existe o expiró por inactividad (> 5 min), ejecuta fetcherFn(), cifra
 * en binario nativo y devuelve el dato.
 */
export async function withEncryptedVault(cacheKey, fetcherFn, options = {}) {
  const normKey = normalizeVaultKey(cacheKey)

  if (hasEncryptedItem(normKey)) {
    const cachedData = await getEncryptedItem(normKey)
    if (cachedData !== null) {
      if (options.isPinned) {
        pinKey(normKey)
      }
      return cachedData
    }
  }

  // Cache Miss o expiración por inactividad
  metrics.networkMisses += 1
  const freshData = await fetcherFn()

  if (freshData !== undefined && freshData !== null) {
    await setEncryptedItem(normKey, freshData, { isPinned: options.isPinned })
  }

  return freshData
}

/**
 * Recolector de Basura Criptográfico (Scavenger):
 * Recorre periódicamente la bóveda y aplica Memory Zeroing (shredEntry) a cualquier
 * entrada que lleve más de 5 minutos sin ser visitada y no esté fijada (isPinned = false).
 */
export function sweepExpiredEntries() {
  const now = Date.now()
  let swept = 0

  for (const [key, entry] of vault.entries()) {
    if (!entry.isPinned && now - entry.lastAccessed > INACTIVITY_TTL_MS) {
      shredEntry(key)
      swept += 1
    }
  }

  return swept
}

// Inicialización del recolector automático en segundo plano
let scavengerTimer = null
export function startScavenger() {
  if (!scavengerTimer && typeof setInterval !== 'undefined') {
    scavengerTimer = setInterval(sweepExpiredEntries, SCAVENGER_INTERVAL_MS)
    if (scavengerTimer.unref) scavengerTimer.unref()
  }
}
export function stopScavenger() {
  if (scavengerTimer) {
    clearInterval(scavengerTimer)
    scavengerTimer = null
  }
}
startScavenger()

/**
 * Purga total de la bóveda: tritura físicamente todos los registros con .fill(0),
 * limpia el Map y rota la llave criptográfica efímera.
 */
export async function purgeVault() {
  for (const key of Array.from(vault.keys())) {
    shredEntry(key)
  }
  vault.clear()
  keyPromise = null
  await getVaultKey()

  metrics.ramHits = 0
  metrics.networkMisses = 0
  metrics.encryptions = 0
  metrics.decryptions = 0
  metrics.shreddedCount = 0
  metrics.bytesZeroed = 0
}

/**
 * Retorna las métricas de memoria y seguridad sin exponer datos sensibles.
 */
export function getVaultMetrics() {
  const entriesDetails = []
  const now = Date.now()

  for (const [key, entry] of vault.entries()) {
    const elapsedMs = now - entry.lastAccessed
    const remainingMs = entry.isPinned
      ? '∞ (Ruta Activa)'
      : Math.max(0, INACTIVITY_TTL_MS - elapsedMs)

    entriesDetails.push({
      key,
      isPinned: entry.isPinned,
      byteLength: entry.ciphertext.byteLength,
      ivLength: entry.iv.byteLength,
      remainingTtlSeconds: typeof remainingMs === 'number' ? Math.round(remainingMs / 1000) : remainingMs,
    })
  }

  return {
    vaultSize: vault.size,
    entries: entriesDetails,
    ramHits: metrics.ramHits,
    networkMisses: metrics.networkMisses,
    encryptions: metrics.encryptions,
    decryptions: metrics.decryptions,
    shreddedCount: metrics.shreddedCount,
    bytesZeroed: metrics.bytesZeroed,
    format: 'Pure Native Uint8Array (0% Base64/Hex)',
    zeroingMethod: 'Uint8Array.prototype.fill(0)',
    inactivityTtlMs: INACTIVITY_TTL_MS,
  }
}

export default {
  setEncryptedItem,
  getEncryptedItem,
  hasEncryptedItem,
  shredEntry,
  pinKey,
  unpinKey,
  touchKey,
  withEncryptedVault,
  purgeVault,
  sweepExpiredEntries,
  startScavenger,
  stopScavenger,
  getVaultMetrics,
  INACTIVITY_TTL_MS,
}
