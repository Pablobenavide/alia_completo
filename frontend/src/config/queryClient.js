/**
 * @file queryClient.js
 * @description Configuración centralizada de TanStack Query v5 contra Doble Caché en RAM.
 *
 * ARQUITECTURA ANTI-DOBLE CACHÉ:
 * - staleTime: Infinity
 *   Mientras el componente está montado en la vista activa, no se re-consulta.
 * - gcTime: 15 * 1000 (15 SEGUNDOS)
 *   Tan pronto el usuario cambia de ruta o el componente se desmonta, TanStack Query
 *   destruye el objeto JSON en texto plano del Heap de V8 tras 15 segundos de gracia.
 * - La persistencia durante la sesión recae EXCLUSIVAMENTE sobre la bóveda binaria
 *   cifrada en RAM (secureVault.js). Si el usuario vuelve a la ruta dentro de los
 *   5 minutos de inactividad, se descifra del Uint8Array de secureVault con 0 peticiones de red.
 */

import { QueryClient } from '@tanstack/react-query'
import { purgeVault } from '../security/secureVault'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: Infinity,
      gcTime: 15 * 1000, // 15 segundos para destruir el texto plano del Heap al desmontar vista
      refetchOnWindowFocus: false,
      refetchOnMount: false,
      refetchOnReconnect: false,
      retry: false,
    },
    mutations: {
      retry: false,
    },
  },
})

/**
 * Destruye integralmente la sesión y rota las llaves criptográficas.
 */
export async function clearAllInRAMState() {
  queryClient.clear()
  await purgeVault()
}

export default queryClient
