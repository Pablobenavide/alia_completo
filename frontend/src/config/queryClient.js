// Configuración centralizada de TanStack Query v5 contra Doble Caché en RAM.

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

// Destruye integralmente la sesión y rota las llaves criptográficas.
export async function clearAllInRAMState() {
  queryClient.clear()
  await purgeVault()
}

export default queryClient
