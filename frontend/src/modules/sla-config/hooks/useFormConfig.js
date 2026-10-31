import { useState } from 'react'

import { FORMULARIO_POR_DEFECTO } from '../data/organizationMock'

export function useFormConfig(localStorageKeys, mostrarMensaje) {
  const [showFormDesigner, setShowFormDesigner] = useState(false)
  const [editingForm, setEditingForm] = useState(null)

  const [savedForm, setSavedForm] = useState(() => {
    try {
      const saved = localStorage.getItem(localStorageKeys.formulario)
      if (saved) {
        const parsed = JSON.parse(saved)
        if (parsed.fields && parsed.fields.length > 0 && typeof parsed.fields[0] === 'string') {
          parsed.fields = parsed.fields.map((f) => ({ type: f, label: '' }))
        }
        return parsed
      }
    } catch (e) {
      console.error(e)
    }
    return FORMULARIO_POR_DEFECTO
  })

  const handleCrear = () => {
    setEditingForm({
      title: '',
      description: '',
      fields: [],
    })
    setShowFormDesigner(true)
  }

  const handleEditar = () => {
    setEditingForm(structuredClone(savedForm))
    setShowFormDesigner(true)
  }

  const handleSaveForm = (formulario) => {
    setSavedForm(structuredClone(formulario))
    localStorage.setItem(localStorageKeys.formulario, JSON.stringify(formulario))
    setShowFormDesigner(false)
    mostrarMensaje('Formulario guardado en este navegador. Sincronización con backend pendiente.', 'info')
  }

  const handleCancelForm = () => {
    setEditingForm(null)
    setShowFormDesigner(false)
  }

  return {
    savedForm,
    editingForm,
    showFormDesigner,
    handleCrear,
    handleEditar,
    handleSaveForm,
    handleCancelForm,
  }
}
