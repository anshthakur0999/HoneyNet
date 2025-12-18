import { render, screen } from '@testing-library/react'
import { TopAttackTypes } from '@/components/dashboard/TopAttackTypes'

describe('TopAttackTypes Component', () => {
  const mockData = [
    { type: 'login_attempt', count: 500 },
    { type: 'command_execution', count: 300 },
    { type: 'port_scan', count: 200 },
    { type: 'exploit_attempt', count: 100 },
    { type: 'brute_force', count: 50 },
  ]

  describe('loading state', () => {
    it('should render loading skeletons when loading', () => {
      render(<TopAttackTypes data={null} loading={true} />)
      
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })

    it('should render loading skeletons when data is null', () => {
      render(<TopAttackTypes data={null} loading={false} />)
      
      const skeletons = screen.getAllByRole('generic').filter(
        el => el.classList.contains('animate-pulse')
      )
      expect(skeletons.length).toBeGreaterThan(0)
    })
  })

  describe('empty state', () => {
    it('should show no data message when data is empty', () => {
      render(<TopAttackTypes data={[]} loading={false} />)
      expect(screen.getByText('No data available')).toBeInTheDocument()
    })
  })

  describe('with data', () => {
    it('should render title', () => {
      render(<TopAttackTypes data={mockData} loading={false} />)
      expect(screen.getByText('Top Attack Types')).toBeInTheDocument()
    })

    it('should render attack type names', () => {
      render(<TopAttackTypes data={mockData} loading={false} />)
      
      expect(screen.getByText('login attempt')).toBeInTheDocument()
      expect(screen.getByText('command execution')).toBeInTheDocument()
      expect(screen.getByText('port scan')).toBeInTheDocument()
    })

    it('should render attack counts', () => {
      render(<TopAttackTypes data={mockData} loading={false} />)
      
      expect(screen.getByText('500')).toBeInTheDocument()
      expect(screen.getByText('300')).toBeInTheDocument()
      expect(screen.getByText('200')).toBeInTheDocument()
    })

    it('should format attack type names (replace underscores)', () => {
      render(<TopAttackTypes data={mockData} loading={false} />)
      
      // Should show "login attempt" not "login_attempt"
      expect(screen.getByText('login attempt')).toBeInTheDocument()
      expect(screen.queryByText('login_attempt')).not.toBeInTheDocument()
    })

    it('should only show top 5 attack types', () => {
      const manyTypes = [
        ...mockData,
        { type: 'sixth_type', count: 25 },
        { type: 'seventh_type', count: 10 },
      ]
      render(<TopAttackTypes data={manyTypes} loading={false} />)
      
      expect(screen.getByText('login attempt')).toBeInTheDocument()
      expect(screen.getByText('brute force')).toBeInTheDocument()
      expect(screen.queryByText('sixth type')).not.toBeInTheDocument()
    })

    it('should format large numbers with locale string', () => {
      const largeData = [
        { type: 'test_attack', count: 1234567 },
      ]
      render(<TopAttackTypes data={largeData} loading={false} />)
      expect(screen.getByText('1,234,567')).toBeInTheDocument()
    })
  })

  describe('progress bars', () => {
    it('should render progress bars for each type', () => {
      const { container } = render(<TopAttackTypes data={mockData} loading={false} />)
      
      // Progress bars are inside the bar container
      const progressBars = container.querySelectorAll('.rounded-full.transition-all')
      expect(progressBars.length).toBe(5)
    })

    it('should have full width for highest count', () => {
      const { container } = render(<TopAttackTypes data={mockData} loading={false} />)
      
      // First progress bar should be 100% (500/500)
      const progressBars = container.querySelectorAll('.rounded-full.transition-all')
      const firstBar = progressBars[0] as HTMLElement
      expect(firstBar.style.width).toBe('100%')
    })

    it('should calculate correct width ratios', () => {
      const { container } = render(<TopAttackTypes data={mockData} loading={false} />)
      
      const progressBars = container.querySelectorAll('.rounded-full.transition-all')
      const secondBar = progressBars[1] as HTMLElement
      // 300/500 = 60%
      expect(secondBar.style.width).toBe('60%')
    })
  })

  describe('colors', () => {
    it('should apply different colors to each bar', () => {
      const { container } = render(<TopAttackTypes data={mockData} loading={false} />)
      
      const progressBars = container.querySelectorAll('.rounded-full.transition-all')
      
      // Check that bars have color classes
      expect(progressBars[0]).toHaveClass('bg-purple-500')
      expect(progressBars[1]).toHaveClass('bg-blue-500')
      expect(progressBars[2]).toHaveClass('bg-cyan-500')
    })
  })

  describe('custom className', () => {
    it('should apply custom className to container', () => {
      const { container } = render(
        <TopAttackTypes data={mockData} loading={false} className="custom-class" />
      )
      
      const card = container.firstChild
      expect(card).toHaveClass('custom-class')
    })
  })
})

