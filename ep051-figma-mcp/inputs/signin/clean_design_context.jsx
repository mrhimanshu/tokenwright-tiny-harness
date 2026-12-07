export default function Signin() {
  return (
    <div data-name="Frame" className="w-[420px] p-[var(--space-8,32px)] bg-[var(--color-bg,#F4F5F9)]">
      <div data-name="SignInCard" className="flex flex-col gap-[var(--space-4,16px)] py-[var(--space-8,32px)] px-[var(--space-6,24px)] bg-[var(--color-surface,#FFFFFF)] rounded-[var(--radius-lg,18px)] shadow-[var(--shadow-card,0_1px_2px_rgba(22,26,46,.06),_0_8px_24px_rgba(22,26,46,.08))]">
        <div data-name="LogoMark" className="w-[40px] h-[40px] rounded-[var(--radius-md,10px)] bg-[var(--color-brand,#5B4BDB)] text-[color:var(--color-surface,#FFFFFF)] text-[length:var(--text-lg,19px)] font-[var(--weight-bold,700)] flex items-center justify-center">A</div>
        <div data-name="Heading" className="flex flex-col gap-[var(--space-1,4px)]">
          <div data-name="Title" className="text-[length:var(--text-xl,26px)] font-[var(--weight-bold,700)] leading-[var(--leading-tight,1.2)]">Welcome back</div>
          <div data-name="Subtitle" className="text-[length:var(--text-sm,14px)] text-[color:var(--color-text-muted,#687089)] leading-[var(--leading-normal,1.45)]">Sign in to your Acme workspace</div>
        </div>
        <div data-name="EmailField" className="flex flex-col gap-[var(--space-2,8px)]">
          <div data-name="FieldLabel" className="text-[length:var(--text-sm,14px)] font-[var(--weight-medium,500)] leading-[var(--leading-normal,1.45)]">Work email</div>
          <div data-name="Input" className="py-[var(--space-3,12px)] px-[var(--space-3,12px)] border border-[var(--color-border,#E2E4EC)] rounded-[var(--radius-sm,6px)] text-[length:var(--text-md,15px)] text-[color:var(--color-text-muted,#687089)] leading-[var(--leading-normal,1.45)] bg-[var(--color-surface,#FFFFFF)]">you@company.com</div>
        </div>
        <div data-name="PasswordField" className="flex flex-col gap-[var(--space-2,8px)]">
          <div data-name="LabelRow" className="flex justify-between items-center">
            <div data-name="FieldLabel" className="text-[length:var(--text-sm,14px)] font-[var(--weight-medium,500)] leading-[var(--leading-normal,1.45)]">Password</div>
            <div data-name="ForgotLink" className="text-[length:var(--text-sm,14px)] font-[var(--weight-medium,500)] text-[color:var(--color-brand,#5B4BDB)] leading-[var(--leading-normal,1.45)]">Forgot?</div>
          </div>
          <div data-name="Input" className="py-[var(--space-3,12px)] px-[var(--space-3,12px)] border border-[var(--color-border,#E2E4EC)] rounded-[var(--radius-sm,6px)] text-[length:var(--text-md,15px)] text-[color:var(--color-text-muted,#687089)] leading-[var(--leading-normal,1.45)] bg-[var(--color-surface,#FFFFFF)]">••••••••••</div>
        </div>
        <div data-name="RememberRow" className="flex items-center gap-[var(--space-2,8px)] text-[length:var(--text-sm,14px)] leading-[var(--leading-normal,1.45)]">
          <div data-name="Checkbox" className="w-[18px] h-[18px] rounded-[4px] bg-[var(--color-brand,#5B4BDB)] text-[color:var(--color-surface,#FFFFFF)] text-[length:11px] font-[var(--weight-bold,700)] flex items-center justify-center">✓</div>
          <div data-name="RememberLabel" className="">Keep me signed in</div>
        </div>
        <div data-name="PrimaryButton" className="py-[var(--space-3,12px)] px-[var(--space-4,16px)] bg-[var(--color-brand,#5B4BDB)] text-[color:var(--color-surface,#FFFFFF)] text-[length:var(--text-md,15px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-md,10px)] text-center leading-[var(--leading-normal,1.45)]">Sign in</div>
        <div data-name="Divider" className="flex items-center gap-[var(--space-3,12px)] text-[length:var(--text-xs,12px)] text-[color:var(--color-text-muted,#687089)] leading-[var(--leading-normal,1.45)]">
          <div data-name="DividerLine" className="[flex:1_1_0%] h-[1px] bg-[var(--color-border,#E2E4EC)]">

          </div>
          <div data-name="DividerLabel" className="">or</div>
          <div data-name="DividerLine" className="[flex:1_1_0%] h-[1px] bg-[var(--color-border,#E2E4EC)]">

          </div>
        </div>
        <div data-name="SecondaryButton" className="py-[var(--space-3,12px)] px-[var(--space-4,16px)] border border-[var(--color-border,#E2E4EC)] text-[color:var(--color-text,#161A2E)] text-[length:var(--text-md,15px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-md,10px)] text-center leading-[var(--leading-normal,1.45)]">Continue with SSO</div>
        <div data-name="Footer" className="text-[length:var(--text-sm,14px)] text-[color:var(--color-text-muted,#687089)] text-center leading-[var(--leading-normal,1.45)]">New to Acme? <span data-name="FooterLink" className="text-[color:var(--color-brand,#5B4BDB)] font-[var(--weight-medium,500)]">Create an account</span></div>
      </div>
    </div>
  );
}
