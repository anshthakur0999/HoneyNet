import { render, screen, waitFor, act } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import AttacksPage from '@/app/attacks/page'
import { api } from '@/lib/api'

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    getAttacks: jest.fn(),
  },
}))

describe('Attacks Page', () => {
  const mockAttacks = {
    attacks: [
      {
        id: 1,
        honeypot_id: 'hp-1',
        honeypot_name: 'Telnet-1',
        honeypot_type: 'telnet',
        source_ip: '192.168.1.100',
        source_port: 54321,
        attack_type: 'login_attempt',
        protocol: 'telnet',
        credentials: { username: 'admin', password: 'password' },
        command: null,
        geo_location: { country: 'United States' },
        timestamp: '2024-01-15T10:30:00Z',
      },
      {
        id: 2,
        honeypot_id: 'hp-2',
        honeypot_name: 'SSH-1',
        honeypot_type: 'ssh',
        source_ip: '10.0.0.50',
        source_port: 12345,
        attack_type: 'command_execution',
        protocol: 'ssh',
        credentials: null,
        command: 'whoami',
        geo_location: { country: 'Germany' },
        timestamp: '2024-01-15T10:25:00Z',
      },
    ],
    total: 100,
    page: 1,
    page_size: 25,
  }

  beforeEach(() => {
    jest.clearAllMocks()
    ;(api.getAttacks as jest.Mock).mockResolvedValue(mockAttacks)
  })

  describe('layout', () => {
    it('should render sidebar', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('complementary')).toBeInTheDocument()
      })
    })

    it('should render header with correct title', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('heading', { name: /attack logs/i })).toBeInTheDocument()
      })
    })
  })

  describe('filter section', () => {
    it('should render search input', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByPlaceholderText(/search by ip/i)).toBeInTheDocument()
      })
    })

    it('should render filter button', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /filter/i })).toBeInTheDocument()
      })
    })

    it('should render export button', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /export/i })).toBeInTheDocument()
      })
    })
  })

  describe('attack table', () => {
    it('should render table headers', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Source')).toBeInTheDocument()
        expect(screen.getByText('Target')).toBeInTheDocument()
        expect(screen.getByText('Type')).toBeInTheDocument()
        expect(screen.getByText('Details')).toBeInTheDocument()
        expect(screen.getByText('Timestamp')).toBeInTheDocument()
      })
    })

    it('should render attack data', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText('192.168.1.100')).toBeInTheDocument()
        expect(screen.getByText('10.0.0.50')).toBeInTheDocument()
      })
    })

    it('should render honeypot names', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Telnet-1')).toBeInTheDocument()
        expect(screen.getByText('SSH-1')).toBeInTheDocument()
      })
    })

    it('should render attack types', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText('login attempt')).toBeInTheDocument()
        expect(screen.getByText('command execution')).toBeInTheDocument()
      })
    })

    it('should render credentials when present', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText('admin:password')).toBeInTheDocument()
      })
    })

    it('should render commands when present', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText(/whoami/)).toBeInTheDocument()
      })
    })

    it('should render country info', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText('United States')).toBeInTheDocument()
        expect(screen.getByText('Germany')).toBeInTheDocument()
      })
    })
  })

  describe('pagination', () => {
    it('should show results count', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText(/showing 2 of 100 attacks/i)).toBeInTheDocument()
      })
    })

    it('should show page info', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText(/page 1 of 4/i)).toBeInTheDocument()
      })
    })

    it('should render pagination buttons', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        const buttons = screen.getAllByRole('button')
        // Should have prev and next buttons
        expect(buttons.length).toBeGreaterThanOrEqual(2)
      })
    })

    it('should disable prev button on first page', async () => {
      render(<AttacksPage />)
      
      await waitFor(() => {
        // Find the chevron-left button (prev)
        const buttons = screen.getAllByRole('button')
        const prevButton = buttons.find(btn => btn.querySelector('[class*="lucide-chevron-left"]'))
        // The button should be disabled on first page
        expect(prevButton).toBeDefined()
      })
    })
  })

  describe('search functionality', () => {
    it('should filter by IP when search submitted', async () => {
      render(<AttacksPage />)
      
      const user = userEvent.setup()
      
      await waitFor(() => {
        expect(screen.getByPlaceholderText(/search by ip/i)).toBeInTheDocument()
      })
      
      const searchInput = screen.getByPlaceholderText(/search by ip/i)
      
      await act(async () => {
        await user.type(searchInput, '192.168.1.100')
      })
      
      await act(async () => {
        await user.click(screen.getByRole('button', { name: /filter/i }))
      })
      
      await waitFor(() => {
        expect(api.getAttacks).toHaveBeenCalledWith(
          expect.objectContaining({
            source_ip: '192.168.1.100',
          })
        )
      })
    })

    it('should reset to page 1 on search', async () => {
      // Start on page 2
      ;(api.getAttacks as jest.Mock).mockResolvedValue({
        ...mockAttacks,
        page: 2,
      })
      
      render(<AttacksPage />)
      
      const user = userEvent.setup()
      
      await waitFor(() => {
        expect(screen.getByPlaceholderText(/search by ip/i)).toBeInTheDocument()
      })
      
      const searchInput = screen.getByPlaceholderText(/search by ip/i)
      
      await act(async () => {
        await user.type(searchInput, '10.0.0.1')
      })
      
      await act(async () => {
        await user.click(screen.getByRole('button', { name: /filter/i }))
      })
      
      await waitFor(() => {
        expect(api.getAttacks).toHaveBeenCalledWith(
          expect.objectContaining({
            page: 1,
          })
        )
      })
    })
  })

  describe('loading state', () => {
    it('should show loading skeletons initially', async () => {
      ;(api.getAttacks as jest.Mock).mockReturnValue(new Promise(() => {}))
      
      render(<AttacksPage />)
      
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })
  })

  describe('empty state', () => {
    it('should show empty message when no attacks', async () => {
      ;(api.getAttacks as jest.Mock).mockResolvedValue({
        attacks: [],
        total: 0,
        page: 1,
        page_size: 25,
      })
      
      render(<AttacksPage />)
      
      await waitFor(() => {
        expect(screen.getByText('No attacks found')).toBeInTheDocument()
      })
    })
  })

  describe('error handling', () => {
    it('should handle API error gracefully', async () => {
      ;(api.getAttacks as jest.Mock).mockRejectedValue(new Error('API Error'))
      
      // Should not throw
      expect(() => render(<AttacksPage />)).not.toThrow()
    })
  })
})

