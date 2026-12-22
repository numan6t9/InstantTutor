import "./style.css";
export const metadata = {
  title: "InstantTutor · Online tutoring in Bangladesh",
  description: "Find a verified student tutor for a one-to-one online class.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
