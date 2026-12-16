import { Link } from 'react-router-dom'
import logo from '../assets/optica-rio-logo.png'
import './Brand.css'

export default function Brand() {
  return <Link className="brand" to="/" aria-label="Óptica Río · Inicio">
    <span className="brand__mark"><img className="brand__image" src={logo} alt="" /></span>
    <span className="brand__wordmark">Óptica Río<span className="brand__tagline">Salud visual</span></span>
  </Link>
}
