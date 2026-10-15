import EncabezadoBandeja from './components/EncabezadoBandeja'
import BandejaAlDia from './components/BandejaAlDia'

export default function BandejaRevision() {
  return (
    <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
      <EncabezadoBandeja />
      <BandejaAlDia />
    </div>
  )
}
