import Link from "next/link";

const sections = [
  { href: "/documents", title: "Documents", text: "Upload, versions and editing" },
  { href: "/requests", title: "Client requests", text: "Client intake with recorded consent" },
  { href: "/reviews", title: "Agent reviews", text: "Contract audit with lawyer approval" },
  { href: "/audit", title: "Audit log", text: "Who, when, which route and which decision" },
];

export default function Home() {
  return (
    <>
      <h1>LexFlow AI</h1>
      <p className="muted">Project skeleton. Demo tenant data is fictional.</p>
      {sections.map((s) => (
        <div className="card" key={s.href}>
          <h3><Link href={s.href}>{s.title}</Link></h3>
          <p className="muted">{s.text}</p>
        </div>
      ))}
    </>
  );
}
