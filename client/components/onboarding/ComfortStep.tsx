import { useState } from 'react';
import { useUpdateComfortSettings } from '../../api/comfort';
import type { ComfortSettingsDTO, OnboardingStateDTO } from '../../types/api';
import { ComfortFields } from '../comfort/ComfortFields';
import { GROUP_PRIVACY_NOTE, limitsForCertification, normalizeLimits, validateComfort } from '../comfort/comfortCopy';
import { Body } from '../ui';
import { OnboardingFrame } from './OnboardingFrame';
import { describeError, stepNumber } from './steps';
import { useAdvance } from './useAdvance';

/** Never send a hidden row's value (e.g. "Sex & nudity" below R), nor a level the pickers no longer offer. */
const saveable = (d: ComfortSettingsDTO): ComfortSettingsDTO => ({
  ...d,
  contentLimits: normalizeLimits(limitsForCertification(d.maxCertification, d.contentLimits)),
});

/** Comfort step: content comfort (the same pickers as Settings → Comfort), saved via PUT /me/settings/comfort. */
export function ComfortStep({ state }: { state: OnboardingStateDTO }) {
  const update = useUpdateComfortSettings();
  const nav = useAdvance(stepNumber('Comfort'));
  const [draft, setDraft] = useState<ComfortSettingsDTO>(() => ({
    ...state.comfort,
    // An older NONE for violence / frightening reads (and is sent) as MILD.
    contentLimits: normalizeLimits(state.comfort.contentLimits),
  }));
  const [localError, setLocalError] = useState<string | null>(null);

  const edit = (patch: Partial<ComfortSettingsDTO>) => {
    setLocalError(null);
    update.reset();
    setDraft((d) => ({ ...d, ...patch }));
  };

  async function next() {
    nav.reset();
    const problem = validateComfort(draft);
    if (problem) {
      setLocalError(problem);
      return;
    }
    try {
      await update.mutateAsync(saveable(draft));
    } catch {
      return;
    }
    await nav.advance();
  }

  return (
    <OnboardingFrame
      step={stepNumber('Comfort')}
      title="Comfort settings"
      subtitle="Hard limits, not preferences: we never suggest anything above them. Change them any time in Settings."
      onBack={nav.back}
      onContinue={() => void next()}
      loading={update.isPending || nav.isPending}
      error={localError ?? describeError(update.error ?? nav.error)}
    >
      <ComfortFields value={draft} onChange={edit} />
      <Body muted className="text-sm">
        {GROUP_PRIVACY_NOTE}
      </Body>
    </OnboardingFrame>
  );
}
