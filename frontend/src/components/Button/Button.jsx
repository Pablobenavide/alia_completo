export default function Button({ 
  children, 
  variant = 'primary', 
  onClick, 
  className = '', 
  disabled = false, 
  type = 'button',
  fullWidth = false,
  size = 'md'
}) {
  const baseStyles = "rounded-lg font-bold transition-colors flex items-center justify-center gap-2 focus:outline-none"
  
  const variants = {
    primary: "bg-primary text-surface hover:bg-primary-hover shadow-sm",
    secondary: "border border-border bg-surface text-foreground hover:bg-neutral-soft shadow-sm",
    danger: "bg-danger text-white hover:bg-red-700 shadow-sm",
    ghost: "text-muted hover:text-foreground",
    success: "bg-success text-surface hover:bg-green-700 shadow-sm"
  }

  const sizes = {
    sm: "px-3 py-1.5 text-xs",
    md: "px-4 py-2 text-sm",
    lg: "px-6 py-3 text-base"
  }

  const classes = [
    baseStyles,
    variants[variant] || variants.primary,
    sizes[size] || sizes.md,
    fullWidth ? "w-full" : "",
    disabled ? "opacity-50 cursor-not-allowed pointer-events-none" : "",
    className
  ].join(" ").trim()

  return (
    <button type={type} onClick={onClick} disabled={disabled} className={classes}>
      {children}
    </button>
  )
}
