import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { DeployHoneypotModal } from '@/components/honeypots/DeployHoneypotModal'
import { api } from '@/lib/api'

// Mock the API
jest.mock('@/lib/api', () => ({
  api: {
    createHoneypot: jest.fn(),
  },
}))

describe('DeployHoneypotModal Component', () => {
  const mockOnClose = jest.fn()
  const mockOnSuccess = jest.fn()

  beforeEach(() => {
    jest.clearAllMocks()
  })

  describe('when closed', () => {
    it('should not render anything when open is false', () => {
      const { container } = render(
        <DeployHoneypotModal
          open={false}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      expect(container.firstChild).toBeNull()
    })
  })

  describe('when open', () => {
    it('should render modal title', () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      expect(screen.getByText('Deploy New Honeypot')).toBeInTheDocument()
    })

    it('should render honeypot type options', () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      expect(screen.getByText('Telnet')).toBeInTheDocument()
      expect(screen.getByText('SSH')).toBeInTheDocument()
      expect(screen.getByText('IP Camera')).toBeInTheDocument()
      expect(screen.getByText('MQTT')).toBeInTheDocument()
    })

    it('should render close button', () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      // Find close button (the X button)
      const buttons = screen.getAllByRole('button')
      expect(buttons.length).toBeGreaterThan(0)
    })
  })

  describe('type selection', () => {
    it('should show configuration form after selecting type', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      expect(screen.getByText('2. Configure Honeypot')).toBeInTheDocument()
      expect(screen.getByLabelText(/name/i)).toBeInTheDocument()
      expect(screen.getByLabelText(/port/i)).toBeInTheDocument()
    })

    it('should set default port based on type', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('SSH'))
      
      const portInput = screen.getByLabelText(/port/i)
      expect(portInput).toHaveValue(22)
    })

    it('should generate unique name on type selection', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      const nameInput = screen.getByLabelText(/name/i) as HTMLInputElement
      expect(nameInput.value).toMatch(/Telnet-/)
    })
  })

  describe('form validation', () => {
    it('should require name field', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      const nameInput = screen.getByLabelText(/name/i)
      expect(nameInput).toBeRequired()
    })

    it('should require port field', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      const portInput = screen.getByLabelText(/port/i)
      expect(portInput).toBeRequired()
    })

    it('should allow editing name', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      const nameInput = screen.getByLabelText(/name/i)
      await user.clear(nameInput)
      await user.type(nameInput, 'My Custom Honeypot')
      
      expect(nameInput).toHaveValue('My Custom Honeypot')
    })

    it('should allow editing port', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      const portInput = screen.getByLabelText(/port/i)
      await user.clear(portInput)
      await user.type(portInput, '2323')
      
      expect(portInput).toHaveValue(2323)
    })
  })

  describe('form submission', () => {
    it('should call createHoneypot API on submit', async () => {
      ;(api.createHoneypot as jest.Mock).mockResolvedValue({
        id: '123',
        name: 'Test',
        status: 'running',
      })
      
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      const nameInput = screen.getByLabelText(/name/i)
      await user.clear(nameInput)
      await user.type(nameInput, 'Test Honeypot')
      
      await user.click(screen.getByRole('button', { name: /deploy honeypot/i }))
      
      await waitFor(() => {
        expect(api.createHoneypot).toHaveBeenCalledWith({
          name: 'Test Honeypot',
          type: 'telnet',
          port: 23,
        })
      })
    })

    it('should call onSuccess after successful creation', async () => {
      ;(api.createHoneypot as jest.Mock).mockResolvedValue({
        id: '123',
        name: 'Test',
        status: 'running',
      })
      
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('SSH'))
      await user.click(screen.getByRole('button', { name: /deploy honeypot/i }))
      
      await waitFor(() => {
        expect(mockOnSuccess).toHaveBeenCalled()
      })
    })

    it('should show error message on failure', async () => {
      ;(api.createHoneypot as jest.Mock).mockRejectedValue(
        new Error('Port already in use')
      )
      
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      await user.click(screen.getByRole('button', { name: /deploy honeypot/i }))
      
      await waitFor(() => {
        expect(screen.getByText('Port already in use')).toBeInTheDocument()
      })
    })
  })

  describe('close behavior', () => {
    it('should call onClose when Cancel clicked', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      await user.click(screen.getByRole('button', { name: /cancel/i }))
      
      expect(mockOnClose).toHaveBeenCalled()
    })

    it('should call onClose when backdrop clicked', async () => {
      render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      // Click the backdrop (the element with bg-black/80)
      const backdrop = document.querySelector('.bg-black\\/80')
      if (backdrop) {
        await user.click(backdrop)
      }
      
      expect(mockOnClose).toHaveBeenCalled()
    })

    it('should reset form state when closed', async () => {
      const { rerender } = render(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      const user = userEvent.setup()
      await user.click(screen.getByText('Telnet'))
      
      // Close and reopen
      rerender(
        <DeployHoneypotModal
          open={false}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      rerender(
        <DeployHoneypotModal
          open={true}
          onClose={mockOnClose}
          onSuccess={mockOnSuccess}
        />
      )
      
      // Configuration form should not be visible
      expect(screen.queryByText('2. Configure Honeypot')).not.toBeInTheDocument()
    })
  })
})

