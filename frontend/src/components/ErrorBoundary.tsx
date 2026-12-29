import { Component, type ReactNode } from "react";

/** Last line of defence: a rendering bug shows a message and a way back, not a blank page. */
export class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  componentDidCatch(error: Error) {
    console.error(error);
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <main role="alert" className="mx-auto max-w-lg px-6 py-24 text-center">
        <h1 className="font-heading text-2xl font-bold text-slate-900">Something went wrong on this screen</h1>
        <p className="mt-2 text-sm text-slate-500">{this.state.error.message}</p>
        <a href="/" className="mt-6 inline-block rounded-lg bg-slate-950 px-4 py-2 text-xs font-semibold text-white">
          Back to the dashboard
        </a>
      </main>
    );
  }
}
