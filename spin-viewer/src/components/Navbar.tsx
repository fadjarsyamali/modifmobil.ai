import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react'
import { ChevronDown, Menu, X } from 'lucide-react'

const PRODUCTS = [
  { label: '360° EXTERIOR SPIN', href: '#', active: true },
  { label: '360° INTERIOR PANOS', href: '#' },
  { label: 'STILLS SET', href: '#' },
  { label: 'VIDEO CLIPS', href: '#' },
]

const LINKS = [
  { label: 'API', href: '#' },
  { label: 'ABOUT', href: '#' },
  { label: 'CONTACT', href: '#' },
]

const linkCls =
  'text-xs font-semibold uppercase tracking-widest text-white transition-colors hover:text-brand focus-visible:text-brand focus-visible:outline-none'

const deskCls = `${linkCls} inline-flex items-center leading-none`

function Logo() {
  return (
    <a href="#" className="flex items-center gap-2 focus-visible:outline-none" aria-label="AUTO360 home">
      <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">
        <circle cx="13" cy="13" r="10" fill="none" stroke="#E87A24" strokeWidth="3" strokeDasharray="47 16" strokeLinecap="round" />
        <path d="M21.5 4.5 L23.5 9.8 L18 9.2 Z" fill="#E87A24" />
      </svg>
      <span className="text-xl font-extrabold tracking-tight text-white">
        AUTO<span className="text-brand">360</span>
      </span>
    </a>
  )
}

function ProductsMenu({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <ul className="py-2">
      {PRODUCTS.map((p) => (
        <li key={p.label}>
          <a
            href={p.href}
            onClick={onNavigate}
            aria-current={p.active ? 'page' : undefined}
            className={`block px-5 py-3 text-xs font-semibold uppercase tracking-widest transition-colors focus-visible:outline-none ${
              p.active
                ? 'bg-[#111111] text-brand'
                : 'text-gray-200 hover:bg-[#111111] hover:text-white focus-visible:bg-[#111111]'
            }`}
          >
            {p.label}
          </a>
        </li>
      ))}
    </ul>
  )
}

export default function Navbar() {
  const [productsOpen, setProductsOpen] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const dropRef = useRef<HTMLLIElement>(null)
  const mobileDropRef = useRef<HTMLLIElement>(null)
  const closeTimer = useRef<number | undefined>(undefined)

  // close dropdown on outside click / Escape
  useEffect(() => {
    const onDown = (e: PointerEvent) => {
      const t = e.target as Node
      if (!dropRef.current?.contains(t) && !mobileDropRef.current?.contains(t)) setProductsOpen(false)
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setProductsOpen(false)
        setMobileOpen(false)
      }
    }
    document.addEventListener('pointerdown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [])

  // hover open with a small close delay so the pointer can travel into the panel
  const hoverOpen = (e: ReactPointerEvent) => {
    if (e.pointerType !== 'mouse') return
    window.clearTimeout(closeTimer.current)
    setProductsOpen(true)
  }
  const hoverClose = (e: ReactPointerEvent) => {
    if (e.pointerType !== 'mouse') return
    closeTimer.current = window.setTimeout(() => setProductsOpen(false), 150)
  }

  return (
    <header className="sticky top-0 z-50 h-[72px] bg-black">
      <nav className="mx-auto flex h-full max-w-[1440px] items-center justify-between px-5 sm:px-8" aria-label="Main">
        <Logo />

        {/* desktop */}
        <ul className="hidden items-center gap-8 lg:flex">
          <li>
            <a href="#" className={deskCls}>
              HOME
            </a>
          </li>
          <li ref={dropRef} className="relative" onPointerEnter={hoverOpen} onPointerLeave={hoverClose}>
            <button
              type="button"
              className={`${deskCls} gap-1.5 ${productsOpen ? 'text-brand' : ''}`}
              aria-expanded={productsOpen}
              aria-haspopup="true"
              onClick={(e) =>
                // mouse users already opened it by hovering: a click keeps it open
                (e.nativeEvent as PointerEvent).pointerType === 'mouse'
                  ? setProductsOpen(true)
                  : setProductsOpen((o) => !o)
              }
            >
              OUR PRODUCTS
              <ChevronDown size={14} className={`transition-transform ${productsOpen ? 'rotate-180' : ''}`} />
            </button>
            <div
              className={`absolute left-1/2 top-full w-64 -translate-x-1/2 pt-6 transition-all duration-150 ${
                productsOpen ? 'visible translate-y-0 opacity-100' : 'invisible -translate-y-1 opacity-0'
              }`}
            >
              <div className="overflow-hidden rounded-md bg-[#1A1A1A] shadow-2xl ring-1 ring-white/5">
                <ProductsMenu onNavigate={() => setProductsOpen(false)} />
              </div>
            </div>
          </li>
          {LINKS.map((l) => (
            <li key={l.label}>
              <a href={l.href} className={deskCls}>
                {l.label}
              </a>
            </li>
          ))}
          <li>
            <a
              href="#"
              className="rounded border border-purple-500 px-5 py-2.5 text-xs font-semibold uppercase tracking-widest text-purple-400 transition-colors hover:bg-purple-500 hover:text-white focus-visible:bg-purple-500 focus-visible:text-white focus-visible:outline-none"
            >
              REQUEST DEMO
            </a>
          </li>
        </ul>

        {/* mobile toggle */}
        <button
          type="button"
          className="flex h-10 w-10 items-center justify-center text-white lg:hidden"
          aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((o) => !o)}
        >
          {mobileOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </nav>

      {/* mobile panel */}
      {mobileOpen && (
        <div className="absolute inset-x-0 top-[72px] max-h-[calc(100dvh-72px)] overflow-y-auto border-t border-white/10 bg-black pb-6 lg:hidden">
          <ul className="flex flex-col">
            <li>
              <a href="#" className={`${linkCls} block px-5 py-4`} onClick={() => setMobileOpen(false)}>
                HOME
              </a>
            </li>
            <li ref={mobileDropRef}>
              <button
                type="button"
                className={`${linkCls} flex w-full items-center justify-between px-5 py-4`}
                aria-expanded={productsOpen}
                onClick={() => setProductsOpen((o) => !o)}
              >
                OUR PRODUCTS
                <ChevronDown size={14} className={`transition-transform ${productsOpen ? 'rotate-180' : ''}`} />
              </button>
              {productsOpen && (
                <div className="bg-[#1A1A1A]">
                  <ProductsMenu onNavigate={() => setMobileOpen(false)} />
                </div>
              )}
            </li>
            {LINKS.map((l) => (
              <li key={l.label}>
                <a href={l.href} className={`${linkCls} block px-5 py-4`} onClick={() => setMobileOpen(false)}>
                  {l.label}
                </a>
              </li>
            ))}
            <li className="px-5 pt-3">
              <a
                href="#"
                className="block rounded border border-purple-500 px-5 py-3 text-center text-xs font-semibold uppercase tracking-widest text-purple-400 transition-colors hover:bg-purple-500 hover:text-white"
              >
                REQUEST DEMO
              </a>
            </li>
          </ul>
        </div>
      )}
    </header>
  )
}
