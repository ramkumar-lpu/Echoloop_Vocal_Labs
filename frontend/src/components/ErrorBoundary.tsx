import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";

interface Props {
  children?: ReactNode;
}

interface State {
  hasError: boolean;
  error: Error | null;
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null
  };

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error("Uncaught error:", error, errorInfo);
  }

  public render() {
    if (this.state.hasError) {
      return (
        <div className="flex flex-col items-center justify-center h-full w-full min-h-[400px] p-6 bg-background text-text-primary">
          <div className="flex flex-col items-center gap-4 max-w-md text-center p-8 border border-border bg-surface-elevated rounded-lg">
            <div className="p-3 bg-danger/10 text-danger rounded-full">
              <AlertTriangle className="w-8 h-8" />
            </div>
            <div>
              <h2 className="text-lg font-bold">Something went wrong</h2>
              <p className="text-xs text-text-secondary mt-1">
                The application encountered an unexpected error while rendering this page.
              </p>
            </div>
            
            <div className="p-3 bg-background border border-border rounded text-[10px] font-mono text-text-secondary w-full text-left overflow-x-auto">
              {this.state.error?.message || "Unknown rendering error"}
            </div>

            <button
              onClick={() => {
                this.setState({ hasError: false, error: null });
                window.location.reload();
              }}
              className="mt-2 flex items-center gap-2 py-2 px-4 bg-primary text-text-primary rounded font-semibold text-xs hover:bg-primary/90 transition-colors"
            >
              <RefreshCw className="w-4 h-4" />
              Reload Application
            </button>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
