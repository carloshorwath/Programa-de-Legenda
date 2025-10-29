import { render, screen } from '@testing-library/react';
import App from './App';

test('renders title', () => {
  render(<App />);
  const titleElement = screen.getByText(/Transcrição de Áudio e Vídeo/i);
  expect(titleElement).toBeInTheDocument();
});
