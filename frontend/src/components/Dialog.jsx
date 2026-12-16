import { useEffect, useRef } from 'react'
import './Dialog.css'

export default function Dialog({ title, onClose, children }) {
  const dialog = useRef(null)
  useEffect(() => {
    const element = dialog.current
    const previousFocus = document.activeElement
    const previousOverflow = document.body.style.overflow
    if (element.showModal) element.showModal()
    else element.setAttribute('open', '')
    document.body.style.overflow = 'hidden'
    return () => {
      if (element.close) element.close()
      document.body.style.overflow = previousOverflow
      if (previousFocus?.isConnected) previousFocus.focus()
    }
  }, [])
  return <dialog className="dialog" aria-label={title} ref={dialog} onCancel={event => {
    event.preventDefault()
    if (!dialog.current.querySelector('[aria-busy="true"]')) onClose()
  }}>{children}</dialog>
}
