import { render, screen, waitFor } from '@testing-library/react'
import DashboardPage from '@/app/page'
import { api } from '@/lib/api'

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    getDashboardStats: jest.fn(),
    getRecentAttacks: jest.fn(),
  },
}))

// Mock components that make their own API calls
jest.mock('@/components/dashboard/LiveAttackFeed', () => ({
  LiveAttackFeed: ({ limit, className }: { limit?: number; className?: string }) => (
    <div data-testid="live-attack-feed" data-limit={limit} className={className}>
      Mock LiveAttackFeed
    </div>
  ),
}))

jest.mock('@/components/dashboard/AttackChart', () => ({
  AttackChart: ({ className }: { className?: string }) => (
    <div data-testid="attack-chart" className={className}>
      Mock AttackChart
    </div>
  ),
}))

describe('Dashboard Page', () => {
  const mockStats = {
    active_honeypots: 5,
    total_attacks_today: 1234,
    total_attacks_week: 5678,
    total_attacks_all: 50000,
    unique_attackers_today: 89,
    unique_attackers_all: 1500,
    top_attack_types: [
      { type: 'login_attempt', count: 500 },
      { type: 'command_execution', count: 300 },
    ],
    top_targeted_honeypots: [],
    attacks_by_hour: [],
  }

  beforeEach(() => {
    jest.clearAllMocks()
    ;(api.getDashboardStats as jest.Mock).mockResolvedValue(mockStats)
    ;(api.getRecentAttacks as jest.Mock).mockResolvedValue([])
  })

  describe('layout', () => {
    it('should render sidebar', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('complementary')).toBeInTheDocument()
      })
    })

    it('should render header with correct title', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByRole('heading', { name: /dashboard/i })).toBeInTheDocument()
      })
    })

    it('should render header description', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Real-time IoT honeypot monitoring')).toBeInTheDocument()
      })
    })
  })

  describe('stats cards', () => {
    it('should fetch dashboard stats on mount', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(api.getDashboardStats).toHaveBeenCalled()
      })
    })

    it('should display active honeypots count', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('5')).toBeInTheDocument()
        expect(screen.getByText('Active Honeypots')).toBeInTheDocument()
      })
    })

    it('should display attacks today count', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('1,234')).toBeInTheDocument()
        expect(screen.getByText('Attacks Today')).toBeInTheDocument()
      })
    })

    it('should display unique attackers count', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('89')).toBeInTheDocument()
        expect(screen.getByText('Unique Attackers')).toBeInTheDocument()
      })
    })

    it('should display total attacks count', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('50,000')).toBeInTheDocument()
        expect(screen.getByText('Total Attacks')).toBeInTheDocument()
      })
    })
  })

  describe('widgets', () => {
    it('should render attack chart', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByTestId('attack-chart')).toBeInTheDocument()
      })
    })

    it('should render top attack types', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByText('Top Attack Types')).toBeInTheDocument()
      })
    })

    it('should render live attack feed', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(screen.getByTestId('live-attack-feed')).toBeInTheDocument()
      })
    })

    it('should pass correct limit to live attack feed', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        const feed = screen.getByTestId('live-attack-feed')
        expect(feed).toHaveAttribute('data-limit', '15')
      })
    })
  })

  describe('data refresh', () => {
    beforeEach(() => {
      jest.useFakeTimers()
    })

    afterEach(() => {
      jest.useRealTimers()
    })

    it('should refresh stats every 30 seconds', async () => {
      render(<DashboardPage />)
      
      await waitFor(() => {
        expect(api.getDashboardStats).toHaveBeenCalledTimes(1)
      })
      
      // Fast-forward 30 seconds
      jest.advanceTimersByTime(30000)
      
      await waitFor(() => {
        expect(api.getDashboardStats).toHaveBeenCalledTimes(2)
      })
    })
  })

  describe('error handling', () => {
    it('should handle API error gracefully', async () => {
      ;(api.getDashboardStats as jest.Mock).mockRejectedValue(new Error('API Error'))
      
      // Should not throw
      expect(() => render(<DashboardPage />)).not.toThrow()
    })
  })

  describe('loading state', () => {
    it('should show loading state initially', async () => {
      ;(api.getDashboardStats as jest.Mock).mockReturnValue(new Promise(() => {}))
      
      render(<DashboardPage />)
      
      // Stats cards should show loading skeletons
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })
  })
})

