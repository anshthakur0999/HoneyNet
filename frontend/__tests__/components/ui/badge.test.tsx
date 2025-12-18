import { render, screen } from '@testing-library/react'
import { Badge } from '@/components/ui/badge'

describe('Badge Component', () => {
  describe('rendering', () => {
    it('should render badge with text', () => {
      render(<Badge>New</Badge>)
      expect(screen.getByText('New')).toBeInTheDocument()
    })

    it('should render badge with children', () => {
      render(
        <Badge>
          <span data-testid="icon">⭐</span> Featured
        </Badge>
      )
      expect(screen.getByTestId('icon')).toBeInTheDocument()
      expect(screen.getByText('Featured')).toBeInTheDocument()
    })
  })

  describe('variants', () => {
    it('should apply default variant styles', () => {
      render(<Badge data-testid="badge">Default</Badge>)
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('bg-primary')
    })

    it('should apply secondary variant styles', () => {
      render(<Badge variant="secondary" data-testid="badge">Secondary</Badge>)
      expect(screen.getByTestId('badge')).toHaveClass('bg-secondary')
    })

    it('should apply destructive variant styles', () => {
      render(<Badge variant="destructive" data-testid="badge">Error</Badge>)
      expect(screen.getByTestId('badge')).toHaveClass('bg-destructive')
    })

    it('should apply outline variant styles', () => {
      render(<Badge variant="outline" data-testid="badge">Outline</Badge>)
      expect(screen.getByTestId('badge')).toHaveClass('text-foreground')
    })

    it('should apply success variant styles', () => {
      render(<Badge variant="success" data-testid="badge">Success</Badge>)
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('bg-emerald-500/20', 'text-emerald-400')
    })

    it('should apply warning variant styles', () => {
      render(<Badge variant="warning" data-testid="badge">Warning</Badge>)
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('bg-yellow-500/20', 'text-yellow-400')
    })

    it('should apply danger variant styles', () => {
      render(<Badge variant="danger" data-testid="badge">Danger</Badge>)
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('bg-red-500/20', 'text-red-400')
    })

    it('should apply info variant styles', () => {
      render(<Badge variant="info" data-testid="badge">Info</Badge>)
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('bg-blue-500/20', 'text-blue-400')
    })

    it('should apply purple variant styles', () => {
      render(<Badge variant="purple" data-testid="badge">Purple</Badge>)
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('bg-purple-500/20', 'text-purple-400')
    })

    it('should apply cyan variant styles', () => {
      render(<Badge variant="cyan" data-testid="badge">Cyan</Badge>)
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('bg-cyan-500/20', 'text-cyan-400')
    })
  })

  describe('styling', () => {
    it('should have rounded-full class for pill shape', () => {
      render(<Badge data-testid="badge">Pill</Badge>)
      expect(screen.getByTestId('badge')).toHaveClass('rounded-full')
    })

    it('should have small text size', () => {
      render(<Badge data-testid="badge">Small</Badge>)
      expect(screen.getByTestId('badge')).toHaveClass('text-xs')
    })

    it('should have semibold font weight', () => {
      render(<Badge data-testid="badge">Bold</Badge>)
      expect(screen.getByTestId('badge')).toHaveClass('font-semibold')
    })

    it('should merge custom className', () => {
      render(
        <Badge data-testid="badge" className="custom-class">
          Custom
        </Badge>
      )
      const badge = screen.getByTestId('badge')
      expect(badge).toHaveClass('custom-class')
      expect(badge).toHaveClass('rounded-full') // default class preserved
    })
  })

  describe('common use cases', () => {
    it('should render status badge for honeypot running', () => {
      render(<Badge variant="success">Running</Badge>)
      expect(screen.getByText('Running')).toBeInTheDocument()
    })

    it('should render status badge for honeypot stopped', () => {
      render(<Badge variant="secondary">Stopped</Badge>)
      expect(screen.getByText('Stopped')).toBeInTheDocument()
    })

    it('should render protocol badge', () => {
      render(<Badge variant="purple">TELNET</Badge>)
      expect(screen.getByText('TELNET')).toBeInTheDocument()
    })

    it('should render live indicator badge', () => {
      render(<Badge variant="danger">LIVE</Badge>)
      expect(screen.getByText('LIVE')).toBeInTheDocument()
    })
  })
})

