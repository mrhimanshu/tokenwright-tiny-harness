export default function Usage() {
  return (
    <div data-name="Frame" className="w-[680px] p-[var(--space-8,32px)] bg-[var(--color-bg,#F4F5F9)]">
      <div data-name="UsagePanel" className="flex flex-col gap-[var(--space-5,20px)] p-[var(--space-6,24px)] bg-[var(--color-surface,#FFFFFF)] border border-[var(--color-border,#E2E4EC)] rounded-[var(--radius-lg,18px)]">
        <div data-name="PanelHeader" className="flex justify-between items-center">
          <div data-name="PanelTitle" className="flex flex-col gap-[2px]">
            <div data-name="TitleText" className="text-[length:var(--text-lg,19px)] font-[var(--weight-semibold,600)] leading-[var(--leading-tight,1.2)]">Usage this week</div>
            <div data-name="TitleMeta" className="text-[length:var(--text-xs,12px)] text-[color:var(--color-text-muted,#687089)] leading-[var(--leading-normal,1.45)]">Dec 1 – Dec 7 · all projects</div>
          </div>
          <div data-name="LivePill" className="flex items-center gap-[6px] py-[var(--space-1,4px)] px-[var(--space-3,12px)] bg-[var(--color-success-soft,#E3F6EE)] text-[color:var(--color-success,#12976A)] text-[length:var(--text-xs,12px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-pill,999px)] leading-[var(--leading-normal,1.45)]">
            <div data-name="LiveDot" className="w-[6px] h-[6px] rounded-[var(--radius-pill,999px)] bg-[var(--color-success,#12976A)]">

            </div>
            <div data-name="LiveLabel" className="">Live</div>
          </div>
        </div>
        <div data-name="StatRow" className="flex gap-[var(--space-4,16px)]">
          <div data-name="StatTile" className="[flex:1_1_0%] flex flex-col gap-[var(--space-2,8px)] p-[var(--space-4,16px)] bg-[var(--color-bg,#F4F5F9)] rounded-[var(--radius-md,10px)]">
            <div data-name="StatLabel" className="text-[length:var(--text-xs,12px)] font-[var(--weight-medium,500)] text-[color:var(--color-text-muted,#687089)] uppercase tracking-[0.04em] leading-[var(--leading-normal,1.45)]">Requests</div>
            <div data-name="StatValue" className="text-[length:var(--text-xl,26px)] font-[var(--weight-bold,700)] leading-[var(--leading-tight,1.2)]">48,210</div>
            <div data-name="DeltaBadge" className="self-start py-[2px] px-[var(--space-2,8px)] bg-[var(--color-success-soft,#E3F6EE)] text-[color:var(--color-success,#12976A)] text-[length:var(--text-xs,12px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-sm,6px)] leading-[var(--leading-normal,1.45)]">+12.4%</div>
          </div>
          <div data-name="StatTile" className="[flex:1_1_0%] flex flex-col gap-[var(--space-2,8px)] p-[var(--space-4,16px)] bg-[var(--color-bg,#F4F5F9)] rounded-[var(--radius-md,10px)]">
            <div data-name="StatLabel" className="text-[length:var(--text-xs,12px)] font-[var(--weight-medium,500)] text-[color:var(--color-text-muted,#687089)] uppercase tracking-[0.04em] leading-[var(--leading-normal,1.45)]">Avg latency</div>
            <div data-name="StatValue" className="text-[length:var(--text-xl,26px)] font-[var(--weight-bold,700)] leading-[var(--leading-tight,1.2)]">182 ms</div>
            <div data-name="DeltaBadge" className="self-start py-[2px] px-[var(--space-2,8px)] bg-[var(--color-success-soft,#E3F6EE)] text-[color:var(--color-success,#12976A)] text-[length:var(--text-xs,12px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-sm,6px)] leading-[var(--leading-normal,1.45)]">−8.1%</div>
          </div>
          <div data-name="StatTile" className="[flex:1_1_0%] flex flex-col gap-[var(--space-2,8px)] p-[var(--space-4,16px)] bg-[var(--color-bg,#F4F5F9)] rounded-[var(--radius-md,10px)]">
            <div data-name="StatLabel" className="text-[length:var(--text-xs,12px)] font-[var(--weight-medium,500)] text-[color:var(--color-text-muted,#687089)] uppercase tracking-[0.04em] leading-[var(--leading-normal,1.45)]">Error rate</div>
            <div data-name="StatValue" className="text-[length:var(--text-xl,26px)] font-[var(--weight-bold,700)] leading-[var(--leading-tight,1.2)]">0.42%</div>
            <div data-name="DeltaBadge" className="self-start py-[2px] px-[var(--space-2,8px)] bg-[var(--color-danger-soft,#FCEBEA)] text-[color:var(--color-danger,#D6453D)] text-[length:var(--text-xs,12px)] font-[var(--weight-semibold,600)] rounded-[var(--radius-sm,6px)] leading-[var(--leading-normal,1.45)]">+0.05%</div>
          </div>
        </div>
        <div data-name="QuotaBlock" className="flex flex-col gap-[var(--space-2,8px)]">
          <div data-name="QuotaLabels" className="flex justify-between text-[length:var(--text-sm,14px)] leading-[var(--leading-normal,1.45)]">
            <div data-name="QuotaName" className="font-[var(--weight-medium,500)]">Monthly quota</div>
            <div data-name="QuotaValue" className="text-[color:var(--color-text-muted,#687089)]">68% of 250,000</div>
          </div>
          <div data-name="QuotaTrack" className="h-[8px] rounded-[var(--radius-pill,999px)] bg-[var(--color-brand-soft,#ECEAFD)]">
            <div data-name="QuotaFill" className="w-[68%] h-[8px] rounded-[var(--radius-pill,999px)] bg-[var(--color-brand,#5B4BDB)]">

            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
