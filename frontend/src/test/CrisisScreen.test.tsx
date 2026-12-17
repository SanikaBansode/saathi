import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import CrisisScreen from '../components/CrisisScreen';
import { I18nProvider } from '../i18n';
import type { SafetyPayload } from '../api/types';

const payload: SafetyPayload = {
  level: 'CRISIS',
  title: 'You deserve support right now.',
  message: 'MindCare cannot handle emergencies. Trained people are ready to listen now.',
  steps: ['Take one slow breath.', 'Call Tele-MANAS at 14416 now.', 'Reach out to a trusted person.'],
  trusted: 'Tell one trusted person how you feel right now.',
  helpline_note: 'Tele-MANAS: free, 24x7, many Indian languages.',
  helplines: [
    { name: 'Tele-MANAS (24x7, free)', number: '14416', tel: 'tel:14416' },
    { name: 'Tele-MANAS alternate', number: '1-800-891-4416', tel: 'tel:18008914416' },
  ],
  emergency_number: '112',
  emergency: 'If there is immediate danger, call 112 or go to the nearest hospital.',
  continue_label: 'Continue later',
};

function renderScreen(onContinue = vi.fn()) {
  render(
    <I18nProvider>
      <CrisisScreen payload={payload} onContinue={onContinue} />
    </I18nProvider>
  );
  return onContinue;
}

describe('CrisisScreen (safety screen)', () => {
  it('shows a blocking alert dialog with helplines and emergency links', () => {
    renderScreen();

    const dialog = screen.getByRole('alertdialog');
    expect(dialog).toHaveAttribute('aria-modal', 'true');
    expect(dialog).toHaveAccessibleName('You deserve support right now.');
    expect(screen.getByText(/MindCare cannot handle emergencies/i)).toBeInTheDocument();

    const primary = screen.getByRole('link', { name: /14416/i });
    expect(primary).toHaveAttribute('href', 'tel:14416');
    expect(primary).toHaveTextContent('Tele-MANAS');

    const alternate = screen.getByRole('link', { name: /1-800-891-4416/i });
    expect(alternate).toHaveAttribute('href', 'tel:18008914416');

    const emergency = screen.getByRole('link', { name: /112/i });
    expect(emergency).toHaveAttribute('href', 'tel:112');

    expect(screen.getByText('Tell one trusted person how you feel right now.')).toBeInTheDocument();
    expect(screen.getByText(/nearest hospital/i)).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /breathe with the circle/i })).toBeInTheDocument();
    for (const step of payload.steps) {
      expect(screen.getByText(step)).toBeInTheDocument();
    }
  });

  it('offers Continue later and calls the handler', async () => {
    const user = userEvent.setup();
    const onContinue = renderScreen();
    const button = screen.getByRole('button', { name: 'Continue later' });
    await user.click(button);
    expect(onContinue).toHaveBeenCalledTimes(1);
  });

  it('falls back to built-in helplines when the payload has none', () => {
    render(
      <I18nProvider>
        <CrisisScreen payload={null} onContinue={() => undefined} />
      </I18nProvider>
    );
    expect(screen.getByRole('link', { name: /14416/i })).toHaveAttribute('href', 'tel:14416');
    expect(screen.getByRole('link', { name: /1-800-891-4416/i })).toHaveAttribute('href', 'tel:18008914416');
    expect(screen.getByRole('button', { name: 'Continue later' })).toBeInTheDocument();
  });
});
