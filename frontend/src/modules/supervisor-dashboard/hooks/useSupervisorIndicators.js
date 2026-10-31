import { useState, useEffect } from 'react'

import { getIndicadoresSupervisor } from '../supervisorDashboard.service'

export function useSupervisorIndicators(idOrganization) {
  const [indicadores, setIndicadores] = useState(null)
  const [slaParams] = useState(() => {
    try {
      const savedSla = localStorage.getItem(`pqr-sla-${idOrganization}`)
      return savedSla ? JSON.parse(savedSla) : {}
    } catch (e) {
      console.error(e)
      return {}
    }
  })

  useEffect(() => {
    let cancel = false
    getIndicadoresSupervisor()
      .then((data) => {
        if (!cancel && data) {
          setIndicadores(data)
        }
      })
      .catch((error) => {
        console.warn('[SupervisorDashboard] No fue posible cargar indicadores:', error?.message)
      })

    return () => {
      cancel = true
    }
  }, [])

  return { indicadores, slaParams }
}
