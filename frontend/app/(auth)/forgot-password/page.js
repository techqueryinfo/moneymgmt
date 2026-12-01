export default function ForgotPasswordPage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-sm flex-col justify-center gap-4 p-6">
      <h1 className="text-2xl font-semibold">Reset password</h1>
      <p className="text-neutral-600">Password reset will be available in a later update.</p>
      <a href="/login" className="text-sm text-neutral-600">
        Back to sign in
      </a>
    </main>
  );
}
