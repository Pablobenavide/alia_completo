export const RESPUESTA_POR_DEFECTO =
  'Estimado(a) ciudadano(a):\n\nEn atención a su solicitud radicada bajo el número indicado, le informamos que de acuerdo con el marco normativo vigente y los procedimientos de nuestra entidad, hemos procedido a la revisión detallada de su caso.\n\nCordialmente,\nEquipo de Gestión de PQR'

export const TICKET_ACTUAL = {
  radicado: 'PET-20261105-001',
  tipo: 'Petición',
  prioridad: 'Alta',
  estado: 'En Revisión',
  diasRestantes: '3 días restantes',
  fechaRadicacion: '05/11/2026, 09:30',
  fechaLimite: '20/11/2026',
  descripcion:
    'Solicito información detallada sobre los cobros efectuados en mi cuenta de ahorros durante el último periodo y la justificación legal de las deducciones aplicadas.',
  ciudadano: 'María Fernanda Gómez',
  documento: 'CC 1.020.345.890',
}

export const BORRADOR_IA = {
  generado:
    'Estimada señora María Fernanda Gómez:\n\nDando respuesta a su derecho de petición radicado con el número PET-20261105-001, y en cumplimiento de los términos establecidos en la Ley 1755 de 2015 (Artículo 14), le informamos que se ha realizado la validación de los cobros efectuados en su cuenta de ahorros CTA-AHO-45892019.\n\nDe conformidad con la Política Interna ARZ-CON-010 y el Estatuto del Consumidor (Ley 1480 de 2011), las transacciones corresponden a las operaciones contractuales informadas en su extracto mensual. Adjuntamos el desglose de los movimientos y saldo disponible para su completa tranquilidad.',
}

export const FUENTES_RAG = [
  {
    id: 'norma-nac-1',
    tipo: 'norma_nacional',
    categoria: 'Norma Nacional',
    titulo: 'Ley 1755 de 2015 - Derecho Fundamental de Petición',
    origen: 'Marco Normativo Nacional (Leyes y Decretos SIC)',
    cita:
      'Artículo 14. Términos para resolver las distintas modalidades de peticiones. Salvo norma legal especial y so pena de sanción disciplinaria, toda petición deberá resolverse dentro de los quince (15) días siguientes a su recepción.',
    texto:
      'Artículo 14. Términos para resolver las distintas modalidades de peticiones. Salvo norma legal especial y so pena de sanción disciplinaria, toda petición deberá resolverse dentro de los quince (15) días siguientes a su recepción.',
    relevancia: '95% Relevancia Legal',
    metadata: {
      ley: '1755 de 2015',
      articulo: '14',
      fuente: 'Congreso de la República de Colombia',
    },
  },
  {
    id: 'norma-int-1',
    tipo: 'norma_interna',
    categoria: 'Norma Interna',
    titulo: 'ARZ-CON-010 Manual y Procedimiento de Atención al Cliente',
    origen: 'Reglamento y Política Interna: ARZ-CON-010_Manual_Atencion_Cliente.docx',
    cita:
      'Capítulo 3.2. Todo reporte sobre cobros en cuentas de ahorros debe ser validado contra el sistema central en un plazo máximo de 48 horas hábiles, garantizando soporte documental de cada débito registrado.',
    texto:
      'Capítulo 3.2. Todo reporte sobre cobros en cuentas de ahorros debe ser validado contra el sistema central en un plazo máximo de 48 horas hábiles, garantizando soporte documental de cada débito registrado.',
    relevancia: '88% Relevancia Interna',
    metadata: {
      codigo: 'ARZ-CON-010',
      version: 'v4.2',
      aprobado_por: 'Comité de Calidad y Servicio',
    },
  },
  {
    id: 'base-rel-1',
    tipo: 'base_relacional',
    categoria: 'Base Relacional (Datos de Cuenta)',
    titulo: 'Datos de Cuenta y Productos Financieros (Cuenta)',
    origen: 'Base de Datos Relacional: external_system.account',
    cita:
      'Número de cuenta: CTA-AHO-45892019 | Tipo: CUENTA_AHORROS | Estado: ACTIVA | Saldo disponible: $3,450,000.00 COP | Última transacción: 04/11/2026 - Débito cuota manejo $14,500.00 COP.',
    texto:
      'Número de cuenta: CTA-AHO-45892019 | Tipo: CUENTA_AHORROS | Estado: ACTIVA | Saldo disponible: $3,450,000.00 COP | Última transacción: 04/11/2026 - Débito cuota manejo $14,500.00 COP.',
    relevancia: 'Dato Relacional Validado',
    metadata: {
      tabla: 'external_system.account',
      cuenta: 'CTA-AHO-45892019',
      fecha_corte: '05/11/2026',
    },
  },
]
