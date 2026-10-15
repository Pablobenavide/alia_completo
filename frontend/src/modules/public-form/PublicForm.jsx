import { useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'

import { FORMULARIO_POR_DEFECTO } from './data/publicFormMock'
import FormularioPublico from './components/FormularioPublico'

export default function PublicForm() {
  const { orgId } = useParams()
  const formConfig = useMemo(() => {
    try {
      const saved = localStorage.getItem(`pqr-form-${orgId}`)
      if (!saved) return FORMULARIO_POR_DEFECTO

      const parsed = JSON.parse(saved)
      if (parsed.fields && parsed.fields.length > 0 && typeof parsed.fields[0] === 'string') {
        parsed.fields = parsed.fields.map(f => ({ type: f, label: '' }))
      }
      return parsed
    } catch (error) {
      console.error(error)
      return null
    }
  }, [orgId])
  const [requestType, setRequestType] = useState('')
  const [error, setError] = useState('')

  const handleSubmit = (e) => {
    e.preventDefault()
    setError('La recepción de solicitudes estará disponible cuando el backend exponga este servicio.')
  }

  if (!formConfig) return null

  return (
    <FormularioPublico
      formConfig={formConfig}
      requestType={requestType}
      onCambiarRequestType={setRequestType}
      onSubmit={handleSubmit}
      error={error}
    />
  )
}
