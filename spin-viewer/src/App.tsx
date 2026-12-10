import Navbar from './components/Navbar'
import SpinViewer from './components/SpinViewer'

export default function App() {
  return (
    <div className="min-h-dvh overflow-x-hidden bg-white font-sans antialiased">
      <Navbar />
      <main>
        <SpinViewer />
      </main>
    </div>
  )
}
