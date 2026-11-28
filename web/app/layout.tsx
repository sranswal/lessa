import type { Metadata } from "next";
import "./styles.css";

export const metadata: Metadata = {
  title: { default: "Lessa · Where learning comes alive", template: "%s · Lessa" },
  description: "A voice-first AI learning space with visual explanations, adaptive practice and saved classes.",
  icons: { icon: "/identity/favicon.png" },
  openGraph: { type: "website", siteName: "Lessa", title: "Lessa · Where learning comes alive", description: "Talk through ideas, watch them take shape, and practice what comes next." },
};

const navigation = [["/features/", "Features"], ["/how-it-works/", "How it works"], ["/subjects/", "Subjects"], ["/demo/", "Product demo"]];

export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>
    <a className="skip" href="#content">Skip to content</a>
    <header className="site-header"><div className="shell header-row">
      <a className="brand" href="/" aria-label="Lessa home"><img src="/identity/logo.webp" alt="" width="142" height="42" /></a>
      <nav className="desktop-nav" aria-label="Product">{navigation.map(([path, label]) => <a key={path} href={path}>{label}</a>)}</nav>
      <div className="header-actions"><a href="/login/">Log in</a><a className="button primary small" href="/signup/">Start learning</a></div>
      <details className="mobile-nav"><summary>Menu</summary><nav aria-label="Product mobile">{navigation.map(([path, label]) => <a key={path} href={path}>{label}</a>)}<a href="/login/">Log in</a><a href="/signup/">Start learning</a></nav></details>
    </div></header>
    <main id="content" tabIndex={-1}>{children}</main>
    <footer className="site-footer"><div className="shell footer-row">
      <div><a className="footer-name" href="/">lessa.</a><p>Where learning comes alive.</p></div>
      <nav aria-label="Footer">{navigation.map(([path, label]) => <a key={path} href={path}>{label}</a>)}<a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/login/">Log in</a></nav>
    </div></footer>
  </body></html>;
}
