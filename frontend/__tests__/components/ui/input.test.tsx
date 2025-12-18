import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Input } from '@/components/ui/input'

describe('Input Component', () => {
  describe('rendering', () => {
    it('should render input element', () => {
      render(<Input placeholder="Enter text" />)
      expect(screen.getByPlaceholderText('Enter text')).toBeInTheDocument()
    })

    it('should render with default type text', () => {
      render(<Input data-testid="input" />)
      expect(screen.getByTestId('input')).toHaveAttribute('type', 'text')
    })
  })

  describe('types', () => {
    it('should render password input', () => {
      render(<Input type="password" data-testid="input" />)
      expect(screen.getByTestId('input')).toHaveAttribute('type', 'password')
    })

    it('should render email input', () => {
      render(<Input type="email" data-testid="input" />)
      expect(screen.getByTestId('input')).toHaveAttribute('type', 'email')
    })

    it('should render number input', () => {
      render(<Input type="number" data-testid="input" />)
      expect(screen.getByTestId('input')).toHaveAttribute('type', 'number')
    })
  })

  describe('interactions', () => {
    it('should handle text input', async () => {
      render(<Input data-testid="input" />)
      const input = screen.getByTestId('input')
      
      const user = userEvent.setup()
      await user.type(input, 'Hello World')
      
      expect(input).toHaveValue('Hello World')
    })

    it('should handle onChange event', async () => {
      const handleChange = jest.fn()
      render(<Input onChange={handleChange} data-testid="input" />)
      
      const user = userEvent.setup()
      await user.type(screen.getByTestId('input'), 'test')
      
      expect(handleChange).toHaveBeenCalled()
    })

    it('should handle onFocus event', async () => {
      const handleFocus = jest.fn()
      render(<Input onFocus={handleFocus} data-testid="input" />)
      
      const user = userEvent.setup()
      await user.click(screen.getByTestId('input'))
      
      expect(handleFocus).toHaveBeenCalled()
    })

    it('should handle onBlur event', async () => {
      const handleBlur = jest.fn()
      render(<Input onBlur={handleBlur} data-testid="input" />)
      
      const user = userEvent.setup()
      await user.click(screen.getByTestId('input'))
      await user.tab()
      
      expect(handleBlur).toHaveBeenCalled()
    })
  })

  describe('states', () => {
    it('should be disabled when disabled prop is true', () => {
      render(<Input disabled data-testid="input" />)
      expect(screen.getByTestId('input')).toBeDisabled()
    })

    it('should not allow input when disabled', async () => {
      render(<Input disabled data-testid="input" />)
      
      const user = userEvent.setup()
      await user.type(screen.getByTestId('input'), 'test')
      
      expect(screen.getByTestId('input')).toHaveValue('')
    })

    it('should show required attribute', () => {
      render(<Input required data-testid="input" />)
      expect(screen.getByTestId('input')).toBeRequired()
    })

    it('should show readonly attribute', () => {
      render(<Input readOnly data-testid="input" />)
      expect(screen.getByTestId('input')).toHaveAttribute('readonly')
    })
  })

  describe('styling', () => {
    it('should apply base styles', () => {
      render(<Input data-testid="input" />)
      const input = screen.getByTestId('input')
      expect(input).toHaveClass('flex', 'h-10', 'w-full', 'rounded-md')
    })

    it('should merge custom className', () => {
      render(<Input className="custom-class" data-testid="input" />)
      const input = screen.getByTestId('input')
      expect(input).toHaveClass('custom-class')
      expect(input).toHaveClass('rounded-md') // default class preserved
    })
  })

  describe('accessibility', () => {
    it('should be focusable', async () => {
      render(<Input data-testid="input" />)
      
      const user = userEvent.setup()
      await user.tab()
      
      expect(screen.getByTestId('input')).toHaveFocus()
    })

    it('should support aria-label', () => {
      render(<Input aria-label="Search input" data-testid="input" />)
      expect(screen.getByLabelText('Search input')).toBeInTheDocument()
    })

    it('should support aria-describedby', () => {
      render(
        <>
          <Input aria-describedby="help-text" data-testid="input" />
          <span id="help-text">Enter your search term</span>
        </>
      )
      expect(screen.getByTestId('input')).toHaveAttribute('aria-describedby', 'help-text')
    })
  })

  describe('controlled input', () => {
    it('should work as controlled component', async () => {
      const ControlledInput = () => {
        const [value, setValue] = React.useState('')
        return (
          <Input
            value={value}
            onChange={(e) => setValue(e.target.value)}
            data-testid="input"
          />
        )
      }

      // Need to import React for this test
      const React = require('react')
      render(<ControlledInput />)
      
      const user = userEvent.setup()
      await user.type(screen.getByTestId('input'), 'controlled')
      
      expect(screen.getByTestId('input')).toHaveValue('controlled')
    })
  })
})

