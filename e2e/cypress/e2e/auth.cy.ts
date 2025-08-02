describe('Authentication Flow', () => {
  beforeEach(() => {
    cy.visit('/');
  });

  describe('User Registration', () => {
    it('should register a new user successfully', () => {
      // Navigate to registration page
      cy.contains('Get Started').click();
      cy.url().should('include', '/register');

      // Fill registration form
      cy.get('input[name="first_name"]').type('Test');
      cy.get('input[name="last_name"]').type('User');
      cy.get('input[name="email"]').type(`test${Date.now()}@example.com`);
      cy.get('input[name="password"]').type('TestPassword123!');
      cy.get('input[name="confirmPassword"]').type('TestPassword123!');

      // Submit form
      cy.get('button[type="submit"]').contains('Create Account').click();

      // Should redirect to dashboard
      cy.url().should('include', '/dashboard');
      cy.contains('Welcome, Test').should('be.visible');
    });

    it('should show validation errors for invalid input', () => {
      cy.contains('Get Started').click();

      // Submit empty form
      cy.get('button[type="submit"]').contains('Create Account').click();

      // Check validation messages
      cy.contains('First name is required').should('be.visible');
      cy.contains('Email is required').should('be.visible');
      cy.contains('Password is required').should('be.visible');
    });

    it('should show error for existing email', () => {
      cy.contains('Get Started').click();

      // Fill form with existing email
      cy.get('input[name="first_name"]').type('Existing');
      cy.get('input[name="last_name"]').type('User');
      cy.get('input[name="email"]').type('existing@example.com');
      cy.get('input[name="password"]').type('TestPassword123!');
      cy.get('input[name="confirmPassword"]').type('TestPassword123!');

      // Mock API response for existing email
      cy.intercept('POST', '**/api/auth/register/', {
        statusCode: 400,
        body: {
          email: ['A user with this email already exists.']
        }
      });

      cy.get('button[type="submit"]').contains('Create Account').click();
      cy.contains('A user with this email already exists').should('be.visible');
    });
  });

  describe('User Login', () => {
    it('should login successfully with valid credentials', () => {
      // Navigate to login page
      cy.contains('Sign In').click();
      cy.url().should('include', '/login');

      // Mock successful login
      cy.intercept('POST', '**/api/auth/login/', {
        statusCode: 200,
        body: {
          access: 'mock-access-token',
          refresh: 'mock-refresh-token',
          user: {
            id: 1,
            email: 'test@example.com',
            first_name: 'Test',
            last_name: 'User',
            is_pro: false
          }
        }
      }).as('loginRequest');

      // Fill login form
      cy.get('input[name="email"]').type('test@example.com');
      cy.get('input[name="password"]').type('TestPassword123!');

      // Submit form
      cy.get('button[type="submit"]').contains('Sign In').click();

      // Wait for login request
      cy.wait('@loginRequest');

      // Should redirect to dashboard
      cy.url().should('include', '/dashboard');
    });

    it('should show error for invalid credentials', () => {
      cy.contains('Sign In').click();

      // Mock failed login
      cy.intercept('POST', '**/api/auth/login/', {
        statusCode: 401,
        body: {
          detail: 'Invalid credentials'
        }
      });

      cy.get('input[name="email"]').type('wrong@example.com');
      cy.get('input[name="password"]').type('WrongPassword');
      cy.get('button[type="submit"]').contains('Sign In').click();

      cy.contains('Invalid credentials').should('be.visible');
    });
  });

  describe('User Logout', () => {
    beforeEach(() => {
      // Login first
      cy.window().then((win) => {
        win.localStorage.setItem('access_token', 'mock-token');
        win.localStorage.setItem('refresh_token', 'mock-refresh');
      });

      // Mock user API call
      cy.intercept('GET', '**/api/auth/user/', {
        statusCode: 200,
        body: {
          id: 1,
          email: 'test@example.com',
          first_name: 'Test',
          last_name: 'User',
          is_pro: false
        }
      });

      cy.visit('/dashboard');
    });

    it('should logout successfully', () => {
      // Open user menu
      cy.get('[data-testid="user-menu-button"]').click();
      
      // Click logout
      cy.contains('Sign out').click();

      // Should redirect to home page
      cy.url().should('eq', Cypress.config().baseUrl + '/');
      
      // Check localStorage is cleared
      cy.window().then((win) => {
        expect(win.localStorage.getItem('access_token')).to.be.null;
        expect(win.localStorage.getItem('refresh_token')).to.be.null;
      });
    });
  });
});