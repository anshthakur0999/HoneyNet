import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Header } from '@/components/layout/Header'

describe('Header Component', () => {
  describe('rendering', () => {
    it('should render the header', () => {
      render(<Header title="Test Title" />)
      expect(screen.getByRole('banner')).toBeInTheDocument()
    })

    it('should render the title', () => {
      render(<Header title="Dashboard" />)
      expect(screen.getByRole('heading', { level: 1, name: /dashboard/i })).toBeInTheDocument()
    })

    it('should render description when provided', () => {
      render(<Header title="Dashboard" description="Real-time monitoring" />)
      expect(screen.getByText('Real-time monitoring')).toBeInTheDocument()
    })

    it('should not render description when not provided', () => {
      render(<Header title="Dashboard" />)
      expect(screen.queryByText(/description/i)).not.toBeInTheDocument()
    })
  })

  describe('search input', () => {
    it('should render search input', () => {
      render(<Header title="Test" />)
      expect(screen.getByPlaceholderText('Search...')).toBeInTheDocument()
    })

    it('should allow typing in search', async () => {
      render(<Header title="Test" />)
      const searchInput = screen.getByPlaceholderText('Search...')

      const user = userEvent.setup()
      await user.type(searchInput, 'honeypot')

      expect(searchInput).toHaveValue('honeypot')
    })
  })

  describe('styling', () => {
    it('should be sticky positioned', () => {
      render(<Header title="Test" />)
      const header = screen.getByRole('banner')
      expect(header).toHaveClass('sticky', 'top-0')
    })

    it('should have blur backdrop', () => {
      render(<Header title="Test" />)
      const header = screen.getByRole('banner')
      expect(header).toHaveClass('backdrop-blur-xl')
    })

    it('should have correct height', () => {
      render(<Header title="Test" />)
      const header = screen.getByRole('banner')
      expect(header).toHaveClass('h-16')
    })
  })

  describe('responsive behavior', () => {
    it('should hide search on small screens', () => {
      render(<Header title="Test" />)
      const searchContainer = screen.getByPlaceholderText('Search...').parentElement
      expect(searchContainer).toHaveClass('hidden', 'md:block')
    })
  })
})

