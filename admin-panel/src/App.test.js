import { render, screen } from '@testing-library/react';
import App from './App';
import { AuthProvider } from './AuthContext';
import { CartProvider } from './CartContexts';

test('renders admin login when unauthenticated', () => {
  window.history.pushState({}, 'Test', '/');

  render(
    <AuthProvider>
      <CartProvider>
        <App />
      </CartProvider>
    </AuthProvider>
  );

  const heading = screen.getByText(/admin login/i);
  expect(heading).toBeInTheDocument();
});
