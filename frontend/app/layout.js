import "./globals.css";
import QueryProvider from "@/providers/query-provider";

export const metadata = {
  title: "Family Money Manager",
  description: "Manage family income, expenses, loans and investments",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>
        <QueryProvider>{children}</QueryProvider>
      </body>
    </html>
  );
}
