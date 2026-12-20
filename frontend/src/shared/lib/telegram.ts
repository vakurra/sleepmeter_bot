export interface TelegramWebApp {
  initData: string;
  colorScheme: "light" | "dark";
  ready(): void;
  expand(): void;
  onEvent(event: "themeChanged", callback: () => void): void;
  offEvent(event: "themeChanged", callback: () => void): void;
}

declare global {
  interface Window {
    Telegram: { WebApp: TelegramWebApp };
  }
}

export function getTelegramWebApp(): TelegramWebApp {
  return window.Telegram.WebApp;
}
