// @vitest-environment jsdom
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';

vi.mock('recharts', () => ({
  Bar: () => null,
  BarChart: () => null,
  CartesianGrid: () => null,
  ResponsiveContainer: () => null,
  Tooltip: () => null,
  XAxis: () => null,
  YAxis: () => null,
}));

describe('results navigation', () => {
  let container: HTMLDivElement;
  let root: ReturnType<typeof createRoot>;
  let scroll: ReturnType<typeof vi.fn<typeof Element.prototype.scrollIntoView>>;

  beforeEach(async () => {
    vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true);
    vi.stubGlobal('matchMedia', vi.fn().mockReturnValue({ matches: false }));
    scroll = vi.fn<typeof Element.prototype.scrollIntoView>();
    Element.prototype.scrollIntoView = scroll;
    container = document.createElement('div');
    document.body.append(container);
    root = createRoot(container);
    await act(async () => root.render(<App />));
    const textarea = container.querySelector('textarea') as HTMLTextAreaElement;
    await act(async () => {
      Object.getOwnPropertyDescriptor(
        HTMLTextAreaElement.prototype,
        'value',
      )?.set?.call(textarea, 'Paris');
      textarea.dispatchEvent(new Event('input', { bubbles: true }));
    });
  });

  afterEach(async () => {
    await act(async () => root.unmount());
    container.remove();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it('scrolls to rendered results after each successful response, including empty results', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ data: [], errors: [] }),
      }),
    );
    const form = container.querySelector('form') as HTMLFormElement;
    expect(scroll).not.toHaveBeenCalled();
    await act(async () =>
      form.dispatchEvent(
        new Event('submit', { bubbles: true, cancelable: true }),
      ),
    );
    expect(container.querySelector('.results')).not.toBeNull();
    expect(scroll).toHaveBeenCalledTimes(1);
    expect(scroll).toHaveBeenCalledWith({ block: 'start', behavior: 'smooth' });
    expect(scroll.mock.instances[0]).toBe(container.querySelector('.results'));
    await act(async () =>
      form.dispatchEvent(
        new Event('submit', { bubbles: true, cancelable: true }),
      ),
    );
    expect(scroll).toHaveBeenCalledTimes(2);
  });

  it('avoids smooth scrolling when reduced motion is preferred', async () => {
    vi.stubGlobal('matchMedia', vi.fn().mockReturnValue({ matches: true }));
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: true,
        json: async () => ({ data: [], errors: [] }),
      }),
    );
    const form = container.querySelector('form') as HTMLFormElement;
    await act(async () =>
      form.dispatchEvent(
        new Event('submit', { bubbles: true, cancelable: true }),
      ),
    );
    expect(matchMedia).toHaveBeenCalledWith('(prefers-reduced-motion: reduce)');
    expect(scroll).toHaveBeenCalledWith({
      block: 'start',
      behavior: 'instant',
    });
  });

  it('does not scroll when the request fails', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new Error('Network error')),
    );
    const form = container.querySelector('form') as HTMLFormElement;
    await act(async () =>
      form.dispatchEvent(
        new Event('submit', { bubbles: true, cancelable: true }),
      ),
    );
    expect(container.querySelector('[role="alert"]')?.textContent).toContain(
      'Network error',
    );
    expect(scroll).not.toHaveBeenCalled();
  });
});
