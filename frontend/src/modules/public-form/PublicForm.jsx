import { useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'

import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'
import { FORMULARIO_POR_DEFECTO } from './data/publicFormMock'
import PublicFormFields from './components/PublicFormFields'
import SubmissionConfirmation from './components/SubmissionConfirmation'

const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

const INITIAL_VALUES = {
  full_name: '',
  document_type: 'CC',
  document_number: '',
  email: '',
  phone: '',
  free_text: '',
}

function parseFieldErrors(detail) {
  const mapped = {}
  if (!Array.isArray(detail)) return mapped
  for (const err of detail) {
    const loc = Array.isArray(err.loc)
      ? err.loc.filter((part) => part !== 'body' && part !== 'claimant')
      : []
    const fieldName = loc[loc.length - 1]
    if (fieldName) {
      mapped[fieldName] = err.msg || 'Valor inválido'
    }
  }
  return mapped
}

export default function PublicForm() {
  const { orgId } = useParams()
  const formConfig = useMemo(() => {
    try {
      const saved = localStorage.getItem(`pqr-form-${orgId || 'default'}`)
      if (!saved) return FORMULARIO_POR_DEFECTO

      const parsed = JSON.parse(saved)
      if (parsed.fields && parsed.fields.length > 0 && typeof parsed.fields[0] === 'string') {
        parsed.fields = parsed.fields.map((f) => ({ type: f, label: '' }))
      }
      return parsed
    } catch (error) {
      console.error(error)
      return FORMULARIO_POR_DEFECTO
    }
  }, [orgId])

  const [values, setValues] = useState(INITIAL_VALUES)
  const [fieldErrors, setFieldErrors] = useState({})
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submittedTicket, setSubmittedTicket] = useState(null)

  const handleFieldChange = (field, value) => {
    setValues((prev) => ({ ...prev, [field]: value }))
    if (fieldErrors[field]) {
      setFieldErrors((prev) => {
        const next = { ...prev }
        delete next[field]
        return next
      })
    }
  }

  const validateClient = () => {
    const errs = {}
    if (values.full_name.trim().length < 3) {
      errs.full_name = 'El nombre completo debe tener al menos 3 caracteres.'
    }
    if (values.document_number.trim().length < 5) {
      errs.document_number = 'El número de documento debe tener al menos 5 caracteres.'
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email.trim())) {
      errs.email = 'Ingrese un correo electrónico válido.'
    }
    if (!/^\d{7,15}$/.test(values.phone.trim())) {
      errs.phone = 'Ingrese un teléfono numérico válido (7 a 15 dígitos).'
    }
    if (values.free_text.trim().length < 15) {
      errs.free_text = 'La descripción debe contener al menos 15 caracteres.'
    }
    return errs
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    const localErrors = validateClient()
    if (Object.keys(localErrors).length > 0) {
      setFieldErrors(localErrors)
      setError('Por favor corrija los campos marcados antes de enviar.')
      return
    }

    setSubmitting(true)
    try {
      const payload = {
        claimant: {
          full_name: values.full_name.trim(),
          document_type: values.document_type,
          document_number: values.document_number.trim(),
          email: values.email.trim(),
          phone: values.phone.trim(),
        },
        free_text: values.free_text.trim(),
      }
      if (orgId && UUID_REGEX.test(orgId)) {
        payload.organization_id = orgId
      }

      const { data } = await apiClient.post(ENDPOINTS.pqrs.crear, payload, { skipAuth: true })
      setSubmittedTicket(data)
    } catch (err) {
      const status = err.status || err.response?.status
      const payload = err.response?.data
      if (status === 422) {
        const parsed = parseFieldErrors(payload?.detail)
        setFieldErrors(parsed)
        setError('Verifique los datos ingresados en los campos señalados.')
      } else if (status === 429) {
        setError('Ha realizado demasiadas solicitudes seguidas. Por favor espere un minuto e intente nuevamente.')
      } else {
        setError(payload?.detail || err.message || 'No fue posible radicar la solicitud.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  const handleReset = () => {
    setSubmittedTicket(null)
    setValues(INITIAL_VALUES)
    setFieldErrors({})
    setError('')
  }

  if (submittedTicket) {
    return <SubmissionConfirmation ticket={submittedTicket} onReset={handleReset} />
  }

  return (
    <PublicFormFields
      formConfig={formConfig}
      values={values}
      onChangeField={handleFieldChange}
      onSubmit={handleSubmit}
      fieldErrors={fieldErrors}
      error={error}
      submitting={submitting}
    />
  )
}
