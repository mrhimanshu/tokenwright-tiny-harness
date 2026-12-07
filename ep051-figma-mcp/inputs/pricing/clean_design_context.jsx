export default function Pricing() {
  return (
    <div data-name="Frame" className="w-[440px] p-[var(--space-8,32px)] bg-[var(--color-bg,#F4F5F9)]">
      <div data-name="PricingCard" className="flex flex-col gap-[var(--space-5,20px)] p-[var(--space-6,24px)] bg-[var(--color-surface,#FFFFFF)] border border-[var(--color-border,#E2E4EC)] rounded-[var(--radius-lg,18px)] shadow-[var(--shadow-card,0_1px_2px_rgba(22,26,46,.06),_0_8px_24px_rgba(22,26,46,.08))]">
        <div data-name="CardHeader" className="flex justify-between items-center">
          <div data-name="PlanName" className="text-[length:var(--text-lg,19px)] font-[var(--weight-semibold,600)] leading-[var(--leading-tight,1.2)]">Team</div>
          <div data-name="PopularBadge" className="py-[var(--space-1,4px)] px-[var(--space-3,12px)] bg-[var(--color-brand-soft,#ECEAFD)] text-[color:var(--color-brand,#5B4BDB)] text-[length:var(--text-xs,12px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-pill,999px)] leading-[var(--leading-normal,1.45)]">Most popular</div>
        </div>
        <div data-name="PriceRow" className="flex items-baseline gap-[var(--space-2,8px)]">
          <div data-name="Price" className="text-[length:var(--text-2xl,40px)] font-[var(--weight-bold,700)] leading-[var(--leading-tight,1.2)]">$24</div>
          <div data-name="PriceUnit" className="text-[length:var(--text-sm,14px)] text-[color:var(--color-text-muted,#687089)] leading-[var(--leading-normal,1.45)]">per seat / month</div>
        </div>
        <p data-name="PlanDescription" className="[margin:0px] text-[length:var(--text-sm,14px)] text-[color:var(--color-text-muted,#687089)] leading-[var(--leading-normal,1.45)]">Everything your team needs to ship design-accurate UI, with shared tokens and review flows.</p>
        <div data-name="FeatureList" className="flex flex-col gap-[var(--space-3,12px)] pt-[var(--space-5,20px)] border-t border-[var(--color-border,#E2E4EC)]">
          <div data-name="FeatureItem" className="flex items-center gap-[var(--space-3,12px)] text-[length:var(--text-md,15px)] leading-[var(--leading-normal,1.45)]">
            <div data-name="CheckIcon" className="w-[20px] h-[20px] [flex:0_0_auto] rounded-[var(--radius-pill,999px)] bg-[var(--color-success-soft,#E3F6EE)] text-[color:var(--color-success,#12976A)] text-[length:var(--text-xs,12px)] font-[var(--weight-bold,700)] flex items-center justify-center">✓</div>
            <div data-name="FeatureLabel" className="">Unlimited projects</div>
          </div>
          <div data-name="FeatureItem" className="flex items-center gap-[var(--space-3,12px)] text-[length:var(--text-md,15px)] leading-[var(--leading-normal,1.45)]">
            <div data-name="CheckIcon" className="w-[20px] h-[20px] [flex:0_0_auto] rounded-[var(--radius-pill,999px)] bg-[var(--color-success-soft,#E3F6EE)] text-[color:var(--color-success,#12976A)] text-[length:var(--text-xs,12px)] font-[var(--weight-bold,700)] flex items-center justify-center">✓</div>
            <div data-name="FeatureLabel" className="">Shared design tokens</div>
          </div>
          <div data-name="FeatureItem" className="flex items-center gap-[var(--space-3,12px)] text-[length:var(--text-md,15px)] leading-[var(--leading-normal,1.45)]">
            <div data-name="CheckIcon" className="w-[20px] h-[20px] [flex:0_0_auto] rounded-[var(--radius-pill,999px)] bg-[var(--color-success-soft,#E3F6EE)] text-[color:var(--color-success,#12976A)] text-[length:var(--text-xs,12px)] font-[var(--weight-bold,700)] flex items-center justify-center">✓</div>
            <div data-name="FeatureLabel" className="">Review links with comments</div>
          </div>
          <div data-name="FeatureItem" className="flex items-center gap-[var(--space-3,12px)] text-[length:var(--text-md,15px)] leading-[var(--leading-normal,1.45)]">
            <div data-name="CheckIcon" className="w-[20px] h-[20px] [flex:0_0_auto] rounded-[var(--radius-pill,999px)] bg-[var(--color-success-soft,#E3F6EE)] text-[color:var(--color-success,#12976A)] text-[length:var(--text-xs,12px)] font-[var(--weight-bold,700)] flex items-center justify-center">✓</div>
            <div data-name="FeatureLabel" className="">Priority support</div>
          </div>
        </div>
        <div data-name="PrimaryButton" className="py-[var(--space-3,12px)] px-[var(--space-4,16px)] bg-[var(--color-brand,#5B4BDB)] text-[color:var(--color-surface,#FFFFFF)] text-[length:var(--text-md,15px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-md,10px)] text-center leading-[var(--leading-normal,1.45)]">Start free trial</div>
        <div data-name="FinePrint" className="text-[length:var(--text-xs,12px)] text-[color:var(--color-text-muted,#687089)] text-center leading-[var(--leading-normal,1.45)]">14 days free. No card required.</div>
      </div>
    </div>
  );
}
