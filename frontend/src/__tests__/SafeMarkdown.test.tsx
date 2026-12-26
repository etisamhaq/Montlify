/**
 * Agent output must not load remote images (an injected image URL can carry
 * private data out with no click) and links must show where they go.
 */

import React from 'react';
import { render, screen } from '@testing-library/react';
import { safeComponents } from '../components/agents/SafeMarkdown';

const Img = safeComponents.img;
const A = safeComponents.a;

test('images are shown as links, never loaded', () => {
  const { container } = render(<Img src="https://attacker.example/x.png?q=secret" alt="chart" />);
  expect(container.querySelector('img')).toBeNull();
  const link = screen.getByRole('link', { name: '[Image: chart]' });
  expect(link).toHaveAttribute('href', 'https://attacker.example/x.png?q=secret');
  expect(link).toHaveAttribute('rel', 'noopener noreferrer nofollow');
});

test('links open safely and show their real host', () => {
  render(<A href="https://evil.example/login">Your bank</A>);
  const link = screen.getByRole('link');
  expect(link).toHaveAttribute('target', '_blank');
  expect(link).toHaveAttribute('rel', 'noopener noreferrer nofollow');
  expect(link).toHaveTextContent('Your bank(evil.example)');
});

test('non-http links are not clickable', () => {
  render(<A href="data:text/html,<script>alert(1)</script>">click</A>);
  expect(screen.queryByRole('link')).toBeNull();
  expect(screen.getByText('click')).toBeInTheDocument();
});
