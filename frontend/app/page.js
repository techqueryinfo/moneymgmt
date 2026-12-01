import Link from "next/link";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-6 p-8">
      <h1 className="text-3xl font-semibold">Family Money Manager</h1>
      <p className="text-neutral-600">Track income, expenses, loans and investments.</p>
      <div className="flex gap-4">
        <Link href="/login" className="rounded bg-neutral-900 px-5 py-2 text-white">Sign in</Link>
        <Link href="/register" className="rounded border border-neutral-300 px-5 py-2">Create account</Link>
      </div>
    </main>
  );
}
