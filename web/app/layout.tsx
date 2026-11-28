import type { Metadata } from "next";
import Link from "next/link";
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
      <Link className="brand" href="/" aria-label="Lessa home"><img src="/identity/logo.webp" alt="" width="142" height="42" /></Link>
      <nav className="desktop-nav" aria-label="Product">{navigation.map(([path, label]) => <Link key={path} href={path}>{label}</Link>)}</nav>
      <div className="header-actions"><Link href="/login/">Log in</Link><Link className="button primary small" href="/signup/">Start learning</Link></div>
      <details className="mobile-nav"><summary>Menu</summary><nav aria-label="Product mobile">{navigation.map(([path, label]) => <Link key={path} href={path}>{label}</Link>)}<Link href="/login/">Log in</Link><Link href="/signup/">Start learning</Link></nav></details>
    </div></header>
    <main id="content">{children}</main>
    <footer className="site-footer"><div className="shell footer-row">
      <div><Link className="footer-name" href="/">lessa.</Link><p>Where learning comes alive.</p></div>
      <nav aria-label="Footer">{navigation.map(([path, label]) => <Link key={path} href={path}>{label}</Link>)}<Link href="/privacy/">Privacy</Link><Link href="/terms/">Terms</Link><Link href="/login/">Log in</Link></nav>
    </div></footer>
  </body></html>;
}
