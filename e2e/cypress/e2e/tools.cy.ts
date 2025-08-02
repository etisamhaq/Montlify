describe('AI Tools', () => {
  beforeEach(() => {
    // Login as authenticated user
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
        is_pro: false,
        monthly_usage_count: 10
      }
    });

    // Mock tools list
    cy.intercept('GET', '**/api/tools/', {
      statusCode: 200,
      body: [
        {
          id: '1',
          name: 'AI Paraphrasing Tool',
          slug: 'paraphrase',
          description: 'Rewrite any text instantly',
          category: 'writing',
          is_premium: false,
          usage_count: 1234
        },
        {
          id: '2',
          name: 'Grammar Checker',
          slug: 'grammar-check',
          description: 'Fix grammar errors',
          category: 'writing',
          is_premium: false,
          usage_count: 567
        },
        {
          id: '3',
          name: 'Essay Writer',
          slug: 'essay-writer',
          description: 'Generate essays',
          category: 'writing',
          is_premium: true,
          usage_count: 890
        }
      ]
    });

    cy.visit('/tools');
  });

  describe('Tools Listing', () => {
    it('should display all available tools', () => {
      cy.contains('AI Paraphrasing Tool').should('be.visible');
      cy.contains('Grammar Checker').should('be.visible');
      cy.contains('Essay Writer').should('be.visible');
    });

    it('should show premium badge on premium tools', () => {
      cy.contains('.card', 'Essay Writer').within(() => {
        cy.contains('Premium').should('be.visible');
      });
    });

    it('should filter tools by category', () => {
      // Mock filtered response
      cy.intercept('GET', '**/api/tools/?category=education', {
        statusCode: 200,
        body: [
          {
            id: '4',
            name: 'Flashcard Creator',
            slug: 'flashcard-creator',
            description: 'Create flashcards',
            category: 'education',
            is_premium: false
          }
        ]
      });

      cy.get('select[name="category"]').select('education');
      cy.contains('Flashcard Creator').should('be.visible');
    });

    it('should search tools by name', () => {
      cy.get('input[placeholder*="Search tools"]').type('paraphrase');
      cy.contains('AI Paraphrasing Tool').should('be.visible');
      cy.contains('Grammar Checker').should('not.exist');
    });
  });

  describe('Using Tools', () => {
    it('should use paraphrasing tool successfully', () => {
      // Navigate to paraphrase tool
      cy.contains('AI Paraphrasing Tool').click();
      cy.url().should('include', '/tools/paraphrase');

      // Mock paraphrase API response
      cy.intercept('POST', '**/api/tools/paraphrase/', {
        statusCode: 200,
        body: {
          result: 'This is the paraphrased text output.',
          usage_id: 123,
          processing_time: 1.5
        }
      }).as('paraphraseRequest');

      // Fill form
      cy.get('textarea[name="text"]').type('This is the original text to paraphrase.');
      cy.get('select[name="mode"]').select('formal');

      // Submit
      cy.get('button[type="submit"]').contains('Paraphrase').click();

      // Wait for response
      cy.wait('@paraphraseRequest');

      // Check result
      cy.contains('This is the paraphrased text output.').should('be.visible');
      cy.contains('Processing time: 1.5s').should('be.visible');
    });

    it('should show error when free user tries premium tool', () => {
      // Navigate to premium tool
      cy.contains('Essay Writer').click();

      // Mock API error response
      cy.intercept('POST', '**/api/tools/essay-writer/', {
        statusCode: 403,
        body: {
          detail: 'This tool requires a Pro subscription'
        }
      });

      cy.get('textarea[name="topic"]').type('Climate Change');
      cy.get('button[type="submit"]').click();

      cy.contains('This tool requires a Pro subscription').should('be.visible');
      cy.contains('Upgrade to Pro').should('be.visible');
    });

    it('should show usage limit warning', () => {
      // Update user to near limit
      cy.intercept('GET', '**/api/auth/user/', {
        statusCode: 200,
        body: {
          id: 1,
          email: 'test@example.com',
          first_name: 'Test',
          last_name: 'User',
          is_pro: false,
          monthly_usage_count: 95
        }
      });

      cy.visit('/tools');
      cy.contains('95 / 100 uses this month').should('be.visible');
      cy.get('.text-yellow-600').should('contain', 'approaching your limit');
    });
  });

  describe('Document Management', () => {
    beforeEach(() => {
      // Mock documents API
      cy.intercept('GET', '**/api/tools/documents/', {
        statusCode: 200,
        body: [
          {
            id: '1',
            title: 'My First Document',
            content: 'Document content here',
            tool_used: 'paraphrase',
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString()
          }
        ]
      });
    });

    it('should save tool output as document', () => {
      cy.visit('/tools/paraphrase');

      // Use tool first
      cy.intercept('POST', '**/api/tools/paraphrase/', {
        statusCode: 200,
        body: {
          result: 'Paraphrased content',
          usage_id: 123
        }
      });

      cy.get('textarea[name="text"]').type('Original text');
      cy.get('button[type="submit"]').contains('Paraphrase').click();

      // Mock save document API
      cy.intercept('POST', '**/api/tools/documents/', {
        statusCode: 201,
        body: {
          id: '2',
          title: 'Paraphrased Document',
          content: 'Paraphrased content',
          tool_used: 'paraphrase'
        }
      }).as('saveDocument');

      // Save result
      cy.get('button').contains('Save Result').click();
      cy.get('input[name="title"]').type('Paraphrased Document');
      cy.get('button[type="submit"]').contains('Save').click();

      cy.wait('@saveDocument');
      cy.contains('Document saved successfully').should('be.visible');
    });

    it('should list saved documents', () => {
      cy.visit('/dashboard');
      cy.contains('Recent Documents').should('be.visible');
      cy.contains('My First Document').should('be.visible');
    });
  });
});