import { useEffect, useState } from 'react'
import { FiX } from 'react-icons/fi'

export default function Modal({ 
  isOpen, 
  onClose, 
  title, 
  subtitle,
  icon,
  iconBg = 'bg-primary-soft',
  iconColor = 'text-primary',
  children, 
  footer,
  maxWidth = 'max-w-lg',
  headerBg = 'bg-background',
  showCloseIcon = true
}) {
  const [prevIsOpen, setPrevIsOpen] = useState(isOpen)
  const [isClosing, setIsClosing] = useState(false)
  const [shouldRender, setShouldRender] = useState(isOpen)

  if (isOpen !== prevIsOpen) {
    setPrevIsOpen(isOpen)
    if (isOpen) {
      setShouldRender(true)
      setIsClosing(false)
    } else if (shouldRender) {
      setIsClosing(true)
    }
  }

  useEffect(() => {
    if (isClosing) {
      const timer = setTimeout(() => {
        setShouldRender(false)
        setIsClosing(false)
      }, 200) // matches our animation duration
      return () => clearTimeout(timer)
    }
  }, [isClosing])

  if (!shouldRender) return null

  return (
    <div className={`fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm ${isClosing ? 'animate-fade-out-bg' : 'animate-fade-in-bg'}`}>
      <div className={`bg-surface rounded-xl shadow-2xl w-full ${maxWidth} overflow-hidden flex flex-col max-h-[90vh] border border-border ${isClosing ? 'animate-zoom-out' : 'animate-zoom-in'}`}>
        
        {/* Header */}
        {(title || showCloseIcon) && (
          <div className={`p-5 border-b border-border flex justify-between items-start ${headerBg}`}>
            <div className="flex items-center gap-3">
              {icon && (
                <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${iconBg} ${iconColor}`}>
                  {icon}
                </div>
              )}
              <div>
                {title && <h2 className="text-lg font-bold text-foreground leading-tight">{title}</h2>}
                {subtitle && <p className="text-xs font-medium text-muted mt-0.5">{subtitle}</p>}
              </div>
            </div>
            {showCloseIcon && (
              <button
                type="button"
                onClick={onClose}
                aria-label="Cerrar modal"
                className="text-muted hover:text-foreground transition-colors ml-4 shrink-0"
              >
                <FiX size={20} />
              </button>
            )}
          </div>
        )}

        {/* Body */}
        <div className="overflow-y-auto bg-background flex-1">
          {children}
        </div>

        {/* Footer */}
        {footer && (
          <div className="p-4 border-t border-border bg-surface flex justify-end gap-3">
            {footer}
          </div>
        )}
      </div>
    </div>
  )
}
