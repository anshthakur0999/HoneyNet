import { render, screen } from '@testing-library/react'
import { Sidebar } from '@/components/layout/Sidebar'

// Mock next/navigation
jest.mock('next/navigation', () => ({
  usePathname: jest.fn(),
}))

import { usePathname } from 'next/navigation'

describe('Sidebar Component', () => {
  beforeEach(() => {
    ;(usePathname as jest.Mock).mockReturnValue('/')
  })

  describe('rendering', () => {
    it('should render the sidebar', () => {
      render(<Sidebar />)
      expect(screen.getByRole('complementary')).toBeInTheDocument()
    })

    it('should render the logo and title', () => {
      render(<Sidebar />)
      expect(screen.getByText('HoneyNet')).toBeInTheDocument()
      expect(screen.getByText('IoT Security Lab')).toBeInTheDocument()
    })

    it('should render navigation links', () => {
      render(<Sidebar />)
      expect(screen.getByRole('link', { name: /dashboard/i })).toBeInTheDocument()
      expect(screen.getByRole('link', { name: /honeypots/i })).toBeInTheDocument()
      expect(screen.getByRole('link', { name: /attack logs/i })).toBeInTheDocument()
      expect(screen.getByRole('link', { name: /analytics/i })).toBeInTheDocument()
    })

    it('should render status indicator', () => {
      render(<Sidebar />)
      expect(screen.getByText('System Active')).toBeInTheDocument()
      expect(screen.getByText('Monitoring attacks')).toBeInTheDocument()
    })
  })

  describe('navigation links', () => {
    it('should have correct href for Dashboard', () => {
      render(<Sidebar />)
      const link = screen.getByRole('link', { name: /dashboard/i })
      expect(link).toHaveAttribute('href', '/')
    })

    it('should have correct href for Honeypots', () => {
      render(<Sidebar />)
      const link = screen.getByRole('link', { name: /honeypots/i })
      expect(link).toHaveAttribute('href', '/honeypots')
    })

    it('should have correct href for Attack Logs', () => {
      render(<Sidebar />)
      const link = screen.getByRole('link', { name: /attack logs/i })
      expect(link).toHaveAttribute('href', '/attacks')
    })

    it('should have correct href for Analytics', () => {
      render(<Sidebar />)
      const link = screen.getByRole('link', { name: /analytics/i })
      expect(link).toHaveAttribute('href', '/analytics')
    })
  })

  describe('active state', () => {
    it('should highlight Dashboard when on root path', () => {
      ;(usePathname as jest.Mock).mockReturnValue('/')
      render(<Sidebar />)
      
      const dashboardLink = screen.getByRole('link', { name: /dashboard/i })
      expect(dashboardLink).toHaveClass('bg-purple-500/20', 'text-purple-400')
    })

    it('should highlight Honeypots when on honeypots path', () => {
      ;(usePathname as jest.Mock).mockReturnValue('/honeypots')
      render(<Sidebar />)
      
      const honeypotsLink = screen.getByRole('link', { name: /honeypots/i })
      expect(honeypotsLink).toHaveClass('bg-purple-500/20', 'text-purple-400')
    })

    it('should highlight Attack Logs when on attacks path', () => {
      ;(usePathname as jest.Mock).mockReturnValue('/attacks')
      render(<Sidebar />)
      
      const attacksLink = screen.getByRole('link', { name: /attack logs/i })
      expect(attacksLink).toHaveClass('bg-purple-500/20', 'text-purple-400')
    })

    it('should highlight Analytics when on analytics path', () => {
      ;(usePathname as jest.Mock).mockReturnValue('/analytics')
      render(<Sidebar />)
      
      const analyticsLink = screen.getByRole('link', { name: /analytics/i })
      expect(analyticsLink).toHaveClass('bg-purple-500/20', 'text-purple-400')
    })

    it('should not highlight non-active links', () => {
      ;(usePathname as jest.Mock).mockReturnValue('/')
      render(<Sidebar />)
      
      const honeypotsLink = screen.getByRole('link', { name: /honeypots/i })
      expect(honeypotsLink).not.toHaveClass('bg-purple-500/20')
      expect(honeypotsLink).toHaveClass('text-gray-400')
    })
  })

  describe('styling', () => {
    it('should be fixed positioned', () => {
      render(<Sidebar />)
      const sidebar = screen.getByRole('complementary')
      expect(sidebar).toHaveClass('fixed')
    })

    it('should have correct width', () => {
      render(<Sidebar />)
      const sidebar = screen.getByRole('complementary')
      expect(sidebar).toHaveClass('w-64')
    })

    it('should have full height', () => {
      render(<Sidebar />)
      const sidebar = screen.getByRole('complementary')
      expect(sidebar).toHaveClass('h-screen')
    })
  })
})

