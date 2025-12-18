import { render, screen, waitFor } from '@testing-library/react'
import { LiveAttackFeed } from '@/components/dashboard/LiveAttackFeed'
import { api } from '@/lib/api'

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    getRecentAttacks: jest.fn(),
  },
}))

describe('LiveAttackFeed Component', () => {
  const mockAttacks = [
    {
      id: 1,
      honeypot_id: 'hp-1',
      honeypot_name: 'Telnet-1',
      honeypot_type: 'telnet',
      source_ip: '192.168.1.100',
      source_port: 54321,
      attack_type: 'login_attempt',
      protocol: 'telnet',
      credentials: { username: 'admin', password: 'admin' },
      command: null,
      geo_location: { country: 'United States', country_code: 'US' },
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
      command: 'cat /etc/passwd',
      geo_location: { country: 'Germany', country_code: 'DE' },
      timestamp: '2024-01-15T10:29:00Z',
    },
  ]

  beforeEach(() => {
    jest.clearAllMocks()
    jest.useFakeTimers()
  })

  afterEach(() => {
    jest.useRealTimers()
  })

  describe('loading state', () => {
    it('should show loading skeletons initially', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockReturnValue(new Promise(() => {}))
      
      render(<LiveAttackFeed />)
      
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })
  })

  describe('empty state', () => {
    it('should show empty message when no attacks', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue([])
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText('No attacks detected yet')).toBeInTheDocument()
        expect(screen.getByText('Deploy honeypots to start collecting data')).toBeInTheDocument()
      })
    })
  })

  describe('with data', () => {
    it('should render title', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText('Live Attack Feed')).toBeInTheDocument()
      })
    })

    it('should render LIVE badge', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText('LIVE')).toBeInTheDocument()
      })
    })

    it('should render attack source IPs', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText('192.168.1.100')).toBeInTheDocument()
        expect(screen.getByText('10.0.0.50')).toBeInTheDocument()
      })
    })

    it('should render attack types', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText('login attempt')).toBeInTheDocument()
        expect(screen.getByText('command execution')).toBeInTheDocument()
      })
    })

    it('should render honeypot names', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText(/Telnet-1/)).toBeInTheDocument()
        expect(screen.getByText(/SSH-1/)).toBeInTheDocument()
      })
    })

    it('should render credentials when present', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText('admin:admin')).toBeInTheDocument()
      })
    })

    it('should render commands when present', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText(/cat \/etc\/passwd/)).toBeInTheDocument()
      })
    })

    it('should render protocol badges', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(screen.getByText('TELNET')).toBeInTheDocument()
        expect(screen.getByText('SSH')).toBeInTheDocument()
      })
    })
  })

  describe('limit prop', () => {
    it('should pass limit to API call', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue([])
      
      render(<LiveAttackFeed limit={5} />)
      
      await waitFor(() => {
        expect(api.getRecentAttacks).toHaveBeenCalledWith(5)
      })
    })

    it('should use default limit of 10', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue([])
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(api.getRecentAttacks).toHaveBeenCalledWith(10)
      })
    })
  })

  describe('polling', () => {
    it('should poll for updates every 5 seconds', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue([])
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(api.getRecentAttacks).toHaveBeenCalledTimes(1)
      })
      
      // Fast-forward 5 seconds
      jest.advanceTimersByTime(5000)
      
      await waitFor(() => {
        expect(api.getRecentAttacks).toHaveBeenCalledTimes(2)
      })
    })

    it('should clean up interval on unmount', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue([])
      
      const { unmount } = render(<LiveAttackFeed />)
      
      await waitFor(() => {
        expect(api.getRecentAttacks).toHaveBeenCalled()
      })
      
      unmount()
      
      // Advance time and verify no more calls
      const callCountAfterUnmount = (api.getRecentAttacks as jest.Mock).mock.calls.length
      jest.advanceTimersByTime(10000)
      
      expect(api.getRecentAttacks).toHaveBeenCalledTimes(callCountAfterUnmount)
    })
  })

  describe('error handling', () => {
    it('should handle API errors gracefully', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockRejectedValue(new Error('API Error'))
      
      // Should not throw
      expect(() => render(<LiveAttackFeed />)).not.toThrow()
      
      await waitFor(() => {
        // Should still render (empty state)
        expect(screen.getByText('Live Attack Feed')).toBeInTheDocument()
      })
    })
  })

  describe('relative time formatting', () => {
    it('should show relative time for each attack', async () => {
      jest.setSystemTime(new Date('2024-01-15T10:31:00Z'))
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue(mockAttacks)
      
      render(<LiveAttackFeed />)
      
      await waitFor(() => {
        // First attack was 1 minute ago
        expect(screen.getByText('1m ago')).toBeInTheDocument()
        // Second attack was 2 minutes ago
        expect(screen.getByText('2m ago')).toBeInTheDocument()
      })
    })
  })

  describe('custom className', () => {
    it('should apply custom className', async () => {
      ;(api.getRecentAttacks as jest.Mock).mockResolvedValue([])
      
      const { container } = render(<LiveAttackFeed className="custom-class" />)
      
      await waitFor(() => {
        expect(container.firstChild).toHaveClass('custom-class')
      })
    })
  })
})

