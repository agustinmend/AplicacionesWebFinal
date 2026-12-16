import { useState } from 'react'
import './ProductImage.css'

export default function ProductImage({ url, name }) {
  const [failedUrl, setFailedUrl] = useState(null)
  return url && failedUrl !== url
    ? <img className="product-image" src={url} alt={name} loading="lazy" referrerPolicy="no-referrer" onError={() => setFailedUrl(url)} />
    : <span className="product-image product-image--placeholder" role="img" aria-label={`${name}: sin imagen`}>Sin imagen</span>
}
