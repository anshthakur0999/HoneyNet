import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { HoneypotCard } from '@/components/honeypots/HoneypotCard'
import { api, Honeypot } from '@/lib/api'

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    startHoneypot: jest.fn(),
    stopHoneypot: jest.fn(),
    deleteHoneypot: jest.fn(),
  },
}))

describe('HoneypotCard Component', () => {
  const mockHoneypot: Honeypot = {
    id: '123e4567-e89b-12d3-a456-426614174000',
    name: 'Test Honeypot',
    type: 'telnet',
    port: 23,
    internal_port: 2323,
    container_id: 'abc123',
    status: 'running',
    ip_address: '172.20.0.5',
    config: {},
    created_at: '2024-01-15T10:00:00Z',
    updated_at: '2024-01-15T10:00:00Z',
    attack_count: 150,
  }

  const mockOnUpdate = jest.fn()

  beforeEach(() => {
    jest.clearAllMocks()
    window.confirm = jest.fn(() => true)
  })

  describe('rendering', () => {
    it('should render honeypot name', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText('Test Honeypot')).toBeInTheDocument()
    })

    it('should render honeypot type', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText(/TELNET/i)).toBeInTheDocument()
    })

    it('should render port number', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText(/Port 23/i)).toBeInTheDocument()
    })

    it('should render attack count', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText('150')).toBeInTheDocument()
    })

    it('should render IP address when available', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText('172.20.0.5')).toBeInTheDocument()
    })

    it('should render dash when IP address is not available', () => {
      const noIpHoneypot = { ...mockHoneypot, ip_address: null }
      render(<HoneypotCard honeypot={noIpHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText('—')).toBeInTheDocument()
    })
  })

  describe('status badge', () => {
    it('should show running status with success badge', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      const badge = screen.getByText('running')
      expect(badge).toBeInTheDocument()
    })

    it('should show stopped status', () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText('stopped')).toBeInTheDocument()
    })

    it('should show error status with danger styling', () => {
      const errorHoneypot = { ...mockHoneypot, status: 'error' }
      render(<HoneypotCard honeypot={errorHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText('error')).toBeInTheDocument()
    })
  })

  describe('action buttons', () => {
    it('should show Stop button when running', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByRole('button', { name: /stop/i })).toBeInTheDocument()
    })

    it('should show Start button when stopped', () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByRole('button', { name: /start/i })).toBeInTheDocument()
    })

    it('should disable delete button when running', () => {
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      const deleteButton = screen.getAllByRole('button').find(
        btn => btn.classList.contains('text-red-400')
      )
      expect(deleteButton).toBeDisabled()
    })

    it('should enable delete button when stopped', () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      const deleteButton = screen.getAllByRole('button').find(
        btn => btn.classList.contains('text-red-400')
      )
      expect(deleteButton).not.toBeDisabled()
    })
  })

  describe('start action', () => {
    it('should call startHoneypot API when Start clicked', async () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      ;(api.startHoneypot as jest.Mock).mockResolvedValue({})
      
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      
      const user = userEvent.setup()
      await user.click(screen.getByRole('button', { name: /start/i }))
      
      expect(api.startHoneypot).toHaveBeenCalledWith(stoppedHoneypot.id)
    })

    it('should call onUpdate after successful start', async () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      ;(api.startHoneypot as jest.Mock).mockResolvedValue({})
      
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      
      const user = userEvent.setup()
      await user.click(screen.getByRole('button', { name: /start/i }))
      
      await waitFor(() => {
        expect(mockOnUpdate).toHaveBeenCalled()
      })
    })
  })

  describe('stop action', () => {
    it('should call stopHoneypot API when Stop clicked', async () => {
      ;(api.stopHoneypot as jest.Mock).mockResolvedValue({})
      
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      
      const user = userEvent.setup()
      await user.click(screen.getByRole('button', { name: /stop/i }))
      
      expect(api.stopHoneypot).toHaveBeenCalledWith(mockHoneypot.id)
    })

    it('should call onUpdate after successful stop', async () => {
      ;(api.stopHoneypot as jest.Mock).mockResolvedValue({})
      
      render(<HoneypotCard honeypot={mockHoneypot} onUpdate={mockOnUpdate} />)
      
      const user = userEvent.setup()
      await user.click(screen.getByRole('button', { name: /stop/i }))
      
      await waitFor(() => {
        expect(mockOnUpdate).toHaveBeenCalled()
      })
    })
  })

  describe('delete action', () => {
    it('should show confirmation dialog before delete', async () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      
      const user = userEvent.setup()
      const deleteButton = screen.getAllByRole('button').find(
        btn => btn.classList.contains('text-red-400')
      )!
      
      await user.click(deleteButton)
      
      expect(window.confirm).toHaveBeenCalled()
    })

    it('should call deleteHoneypot API when confirmed', async () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      ;(api.deleteHoneypot as jest.Mock).mockResolvedValue({})
      
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      
      const user = userEvent.setup()
      const deleteButton = screen.getAllByRole('button').find(
        btn => btn.classList.contains('text-red-400')
      )!
      
      await user.click(deleteButton)
      
      expect(api.deleteHoneypot).toHaveBeenCalledWith(stoppedHoneypot.id)
    })

    it('should not delete when confirmation cancelled', async () => {
      const stoppedHoneypot = { ...mockHoneypot, status: 'stopped' }
      window.confirm = jest.fn(() => false)
      
      render(<HoneypotCard honeypot={stoppedHoneypot} onUpdate={mockOnUpdate} />)
      
      const user = userEvent.setup()
      const deleteButton = screen.getAllByRole('button').find(
        btn => btn.classList.contains('text-red-400')
      )!
      
      await user.click(deleteButton)
      
      expect(api.deleteHoneypot).not.toHaveBeenCalled()
    })
  })

  describe('different honeypot types', () => {
    it('should render SSH honeypot correctly', () => {
      const sshHoneypot = { ...mockHoneypot, type: 'ssh', port: 22 }
      render(<HoneypotCard honeypot={sshHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText(/SSH/i)).toBeInTheDocument()
    })

    it('should render HTTP Camera honeypot correctly', () => {
      const httpHoneypot = { ...mockHoneypot, type: 'http_camera', port: 8080 }
      render(<HoneypotCard honeypot={httpHoneypot} onUpdate={mockOnUpdate} />)
      expect(screen.getByText(/HTTP CAMERA/i)).toBeInTheDocument()
    })
  })
})

