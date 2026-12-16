import './Button.css'

export default function Button({ children, type = 'button', variant = 'primary', size, className = '', ...props }) {
  const classes = ['button', variant !== 'primary' && `button--${variant}`, size && `button--${size}`, className].filter(Boolean).join(' ')
  return <button className={classes} type={type} {...props}>{children}</button>
}
