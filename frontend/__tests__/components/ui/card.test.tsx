import { render, screen } from '@testing-library/react'
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
  CardFooter,
} from '@/components/ui/card'

describe('Card Components', () => {
  describe('Card', () => {
    it('should render card with children', () => {
      render(
        <Card>
          <div data-testid="child">Content</div>
        </Card>
      )
      expect(screen.getByTestId('child')).toBeInTheDocument()
    })

    it('should apply base styles', () => {
      render(<Card data-testid="card">Content</Card>)
      const card = screen.getByTestId('card')
      expect(card).toHaveClass('rounded-xl', 'border', 'bg-black/40')
    })

    it('should accept custom className', () => {
      render(<Card data-testid="card" className="custom-class">Content</Card>)
      expect(screen.getByTestId('card')).toHaveClass('custom-class')
    })
  })

  describe('CardHeader', () => {
    it('should render header content', () => {
      render(
        <Card>
          <CardHeader>
            <div data-testid="header-content">Header</div>
          </CardHeader>
        </Card>
      )
      expect(screen.getByTestId('header-content')).toBeInTheDocument()
    })

    it('should apply padding', () => {
      render(
        <Card>
          <CardHeader data-testid="header">Header</CardHeader>
        </Card>
      )
      expect(screen.getByTestId('header')).toHaveClass('p-6')
    })
  })

  describe('CardTitle', () => {
    it('should render as h3 element', () => {
      render(
        <Card>
          <CardHeader>
            <CardTitle>My Title</CardTitle>
          </CardHeader>
        </Card>
      )
      expect(screen.getByRole('heading', { level: 3, name: /my title/i })).toBeInTheDocument()
    })

    it('should apply typography styles', () => {
      render(
        <Card>
          <CardHeader>
            <CardTitle data-testid="title">Title</CardTitle>
          </CardHeader>
        </Card>
      )
      expect(screen.getByTestId('title')).toHaveClass('text-2xl', 'font-semibold')
    })
  })

  describe('CardDescription', () => {
    it('should render description text', () => {
      render(
        <Card>
          <CardHeader>
            <CardDescription>This is a description</CardDescription>
          </CardHeader>
        </Card>
      )
      expect(screen.getByText('This is a description')).toBeInTheDocument()
    })

    it('should apply muted text styles', () => {
      render(
        <Card>
          <CardHeader>
            <CardDescription data-testid="desc">Description</CardDescription>
          </CardHeader>
        </Card>
      )
      expect(screen.getByTestId('desc')).toHaveClass('text-sm', 'text-muted-foreground')
    })
  })

  describe('CardContent', () => {
    it('should render content', () => {
      render(
        <Card>
          <CardContent>
            <p>Card body content</p>
          </CardContent>
        </Card>
      )
      expect(screen.getByText('Card body content')).toBeInTheDocument()
    })

    it('should have correct padding', () => {
      render(
        <Card>
          <CardContent data-testid="content">Content</CardContent>
        </Card>
      )
      expect(screen.getByTestId('content')).toHaveClass('p-6', 'pt-0')
    })
  })

  describe('CardFooter', () => {
    it('should render footer content', () => {
      render(
        <Card>
          <CardFooter>
            <button>Action</button>
          </CardFooter>
        </Card>
      )
      expect(screen.getByRole('button', { name: /action/i })).toBeInTheDocument()
    })

    it('should use flexbox layout', () => {
      render(
        <Card>
          <CardFooter data-testid="footer">Footer</CardFooter>
        </Card>
      )
      expect(screen.getByTestId('footer')).toHaveClass('flex', 'items-center')
    })
  })

  describe('composed card', () => {
    it('should render complete card structure', () => {
      render(
        <Card>
          <CardHeader>
            <CardTitle>Dashboard</CardTitle>
            <CardDescription>Overview of your honeypots</CardDescription>
          </CardHeader>
          <CardContent>
            <p>Main content goes here</p>
          </CardContent>
          <CardFooter>
            <button>View Details</button>
          </CardFooter>
        </Card>
      )

      expect(screen.getByRole('heading', { name: /dashboard/i })).toBeInTheDocument()
      expect(screen.getByText(/overview of your honeypots/i)).toBeInTheDocument()
      expect(screen.getByText(/main content goes here/i)).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /view details/i })).toBeInTheDocument()
    })
  })
})

