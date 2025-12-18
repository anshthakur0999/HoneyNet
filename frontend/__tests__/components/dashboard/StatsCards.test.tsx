import { render, screen } from '@testing-library/react'
import { StatsCards } from '@/components/dashboard/StatsCards'

describe('StatsCards Component', () => {
  const mockStats = {
    active_honeypots: 5,
    total_attacks_today: 1234,
    total_attacks_week: 5678,
    total_attacks_all: 50000,
    unique_attackers_today: 89,
    unique_attackers_all: 1500,
    top_attack_types: [],
    top_targeted_honeypots: [],
    attacks_by_hour: [],
  }

  describe('loading state', () => {
    it('should render loading skeletons when loading', () => {
      render(<StatsCards stats={null} loading={true} />)
      
      // Should render 4 skeleton cards
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })

    it('should render loading skeletons when stats is null', () => {
      render(<StatsCards stats={null} loading={false} />)
      
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })
  })

  describe('with data', () => {
    it('should render active honeypots count', () => {
      render(<StatsCards stats={mockStats} loading={false} />)
      expect(screen.getByText('Active Honeypots')).toBeInTheDocument()
      expect(screen.getByText('5')).toBeInTheDocument()
    })

    it('should render attacks today count', () => {
      render(<StatsCards stats={mockStats} loading={false} />)
      expect(screen.getByText('Attacks Today')).toBeInTheDocument()
      expect(screen.getByText('1,234')).toBeInTheDocument()
    })

    it('should render unique attackers count', () => {
      render(<StatsCards stats={mockStats} loading={false} />)
      expect(screen.getByText('Unique Attackers')).toBeInTheDocument()
      expect(screen.getByText('89')).toBeInTheDocument()
    })

    it('should render total attacks count', () => {
      render(<StatsCards stats={mockStats} loading={false} />)
      expect(screen.getByText('Total Attacks')).toBeInTheDocument()
      expect(screen.getByText('50,000')).toBeInTheDocument()
    })

    it('should format large numbers with commas', () => {
      const largeStats = {
        ...mockStats,
        total_attacks_all: 1234567,
      }
      render(<StatsCards stats={largeStats} loading={false} />)
      expect(screen.getByText('1,234,567')).toBeInTheDocument()
    })
  })

  describe('layout', () => {
    it('should render 4 stat cards', () => {
      render(<StatsCards stats={mockStats} loading={false} />)
      
      const statTitles = [
        'Active Honeypots',
        'Attacks Today',
        'Unique Attackers',
        'Total Attacks',
      ]
      
      statTitles.forEach(title => {
        expect(screen.getByText(title)).toBeInTheDocument()
      })
    })

    it('should use grid layout', () => {
      const { container } = render(<StatsCards stats={mockStats} loading={false} />)
      const grid = container.firstChild
      expect(grid).toHaveClass('grid', 'gap-4')
    })
  })

  describe('icons', () => {
    it('should render icons for each stat', () => {
      render(<StatsCards stats={mockStats} loading={false} />)
      
      // Icons are wrapped in colored containers
      const iconContainers = screen.getAllByRole('generic').filter(
        el => el.classList.contains('rounded-lg') && 
              (el.classList.contains('bg-emerald-500/20') ||
               el.classList.contains('bg-orange-500/20') ||
               el.classList.contains('bg-purple-500/20') ||
               el.classList.contains('bg-blue-500/20'))
      )
      expect(iconContainers.length).toBe(4)
    })
  })

  describe('zero values', () => {
    it('should display zero correctly', () => {
      const zeroStats = {
        ...mockStats,
        active_honeypots: 0,
        total_attacks_today: 0,
      }
      render(<StatsCards stats={zeroStats} loading={false} />)
      
      // Should find at least two "0" values
      const zeros = screen.getAllByText('0')
      expect(zeros.length).toBeGreaterThanOrEqual(2)
    })
  })
})

