import { useEffect } from 'react'
import { FiCheckCircle, FiInfo, FiAlertCircle } from 'react-icons/fi'

// type: 'success' | 'error' | 'info'
export default function Message({ message, type = 'success', onClose }) {
  useEffect(() => {
    if (!message) return
    const timer = setTimeout(() => {
      onClose()
    }, 3000)
    return () => clearTimeout(timer)
  }, [message, onClose])

  if (!message) return null

  const getIcon = () => {
    switch (type) {
      case 'success': return <FiCheckCircle size={20} className="text-success" />
      case 'error': return <FiAlertCircle size={20} className="text-danger" />
      case 'info':
      default: return <FiInfo size={20} className="text-primary" />
    }
  }

  return (
    <div className="fixed bottom-6 right-6 z-50 animate-fade-in-down">
      <div className={`flex items-center gap-3 px-4 py-3 rounded-lg border shadow-lg bg-surface`}>
        {getIcon()}
        <span className="font-bold text-sm text-foreground">{message}</span>
      </div>
    </div>
  )
}
