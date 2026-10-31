import { useState, useCallback } from 'react'

export function useModalState(delay = 200) {
  const [selected, setSelected] = useState(null)
  const [isClosing, setIsClosing] = useState(false)

  const handleOpen = useCallback((item) => {
    setSelected(item)
    setIsClosing(false)
  }, [])

  const handleClose = useCallback(() => {
    setIsClosing(true)
    setTimeout(() => {
      setSelected(null)
      setIsClosing(false)
    }, delay)
  }, [delay])

  return [selected, isClosing, handleOpen, handleClose]
}
