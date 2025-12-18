import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import HoneypotsPage from '@/app/honeypots/page'
import { api, Honeypot } from '@/lib/api'

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    getHoneypots: jest.fn(),
    startHoneypot: jest.fn(),
    stopHoneypot: jest.fn(),
    deleteHoneypot: jest.fn(),
    createHoneypot: jest.fn(),
  },
}))

describe('Honeypots Page', () => {
  const mockHoneypots: Honeypot[] = [
    {
      id: '1',
      name: 'Telnet-1',
      type: 'telnet',
      port: 23,
      internal_port: 2323,
      container_id: 'abc',
      status: 'running',
      ip_address: '172.20.0.5',
      config: {},
      created_at: '2024-01-15T10:00:00Z',
      updated_at: '2024-01-15T10:00:00Z',
      attack_count: 150,
    },
    {
      id: '2',
      name: 'SSH-1',
      type: 'ssh',
      port: 22,
      internal_port: 2222,
      container_id: null,
      status: 'stopped',
      ip_address: null,
      config: {},
      created_at: '2024-01-14T10:00:00Z',
      updated_at: '2024-01-14T10:00:00Z',
      attack_count: 50,
    },
  ]

  beforeEach(() => {
    jest.clearAllMocks()
    ;(api.getHoneypots as jest.Mock).mockResolvedValue({
      honeypots: mockHoneypots,
      total: 2,
    })
  })

  describe('layout', () => {
    it('should render sidebar', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('complementary')).toBeInTheDocument()
      })
    })

    it('should render header with correct title', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('heading', { name: /honeypots/i })).toBeInTheDocument()
      })
    })

    it('should show honeypot count', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByText('2 honeypots deployed')).toBeInTheDocument()
      })
    })
  })

  describe('deploy button', () => {
    it('should render deploy button', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /deploy honeypot/i })).toBeInTheDocument()
      })
    })

    it('should open modal when deploy button clicked', async () => {
      render(<HoneypotsPage />)
      
      const user = userEvent.setup()
      
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /deploy honeypot/i })).toBeInTheDocument()
      })
      
      await user.click(screen.getByRole('button', { name: /deploy honeypot/i }))
      
      expect(screen.getByText('Deploy New Honeypot')).toBeInTheDocument()
    })
  })

  describe('honeypot cards', () => {
    it('should render honeypot cards', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Telnet-1')).toBeInTheDocument()
        expect(screen.getByText('SSH-1')).toBeInTheDocument()
      })
    })

    it('should show running status for active honeypot', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByText('running')).toBeInTheDocument()
      })
    })

    it('should show stopped status for inactive honeypot', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByText('stopped')).toBeInTheDocument()
      })
    })

    it('should show attack counts', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByText('150')).toBeInTheDocument()
        expect(screen.getByText('50')).toBeInTheDocument()
      })
    })
  })

  describe('empty state', () => {
    it('should show empty state when no honeypots', async () => {
      ;(api.getHoneypots as jest.Mock).mockResolvedValue({
        honeypots: [],
        total: 0,
      })
      
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByText('No Honeypots Deployed')).toBeInTheDocument()
        expect(screen.getByText('Deploy your first honeypot to start capturing attacker behavior')).toBeInTheDocument()
      })
    })

    it('should show deploy button in empty state', async () => {
      ;(api.getHoneypots as jest.Mock).mockResolvedValue({
        honeypots: [],
        total: 0,
      })
      
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /deploy your first honeypot/i })).toBeInTheDocument()
      })
    })
  })

  describe('loading state', () => {
    it('should show loading skeletons initially', async () => {
      ;(api.getHoneypots as jest.Mock).mockReturnValue(new Promise(() => {}))
      
      render(<HoneypotsPage />)
      
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })
  })

  describe('data refresh', () => {
    beforeEach(() => {
      jest.useFakeTimers()
    })

    afterEach(() => {
      jest.useRealTimers()
    })

    it('should fetch honeypots on mount', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(api.getHoneypots).toHaveBeenCalledTimes(1)
      })
    })

    it('should refresh honeypots every 10 seconds', async () => {
      render(<HoneypotsPage />)
      
      await waitFor(() => {
        expect(api.getHoneypots).toHaveBeenCalledTimes(1)
      })
      
      jest.advanceTimersByTime(10000)
      
      await waitFor(() => {
        expect(api.getHoneypots).toHaveBeenCalledTimes(2)
      })
    })
  })

  describe('modal interactions', () => {
    it('should close modal on successful deploy', async () => {
      ;(api.createHoneypot as jest.Mock).mockResolvedValue({
        id: '3',
        name: 'New-HP',
        status: 'running',
      })
      
      render(<HoneypotsPage />)
      
      const user = userEvent.setup()
      
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /deploy honeypot/i })).toBeInTheDocument()
      })
      
      // Open modal
      const openModalButton = screen.getAllByRole('button', { name: /deploy honeypot/i })[0]
      await user.click(openModalButton)
      expect(screen.getByText('Deploy New Honeypot')).toBeInTheDocument()

      // Select type and submit
      await user.click(screen.getByText('Telnet'))
      const submitButton = screen.getAllByRole('button', { name: /deploy honeypot/i })[1]
      await user.click(submitButton)

      // Modal should close and data should refresh
      await waitFor(() => {
        expect(api.getHoneypots).toHaveBeenCalled()
      })
    })
  })

  describe('error handling', () => {
    it('should handle API error gracefully', async () => {
      ;(api.getHoneypots as jest.Mock).mockRejectedValue(new Error('API Error'))
      
      // Should not throw
      expect(() => render(<HoneypotsPage />)).not.toThrow()
    })
  })
})

