import { Application, MigrationProposal } from '../types';

export interface MigrationEligibility {
  isEligible: boolean;
  blockReason?: string;
}

/**
 * Authoritative client-side migration eligibility check.
 * Mirrors the deterministic backend safety policy in MigrationService.approve_proposal.
 *
 * Rules:
 * 1. Proposal must be in 'pending' status.
 * 2. Proposal decision must be exactly 'migrate'.
 * 3. Candidate quality score must meet or exceed configured minimum threshold (default 90.0).
 * 4. Quality regression (baseline - candidate) must not exceed maximum allowed (default 3.0).
 * 5. Cost savings must be verified:
 *    - Cannot be null/unmeasured
 *    - Cannot be negative (cost increase / more expensive candidate)
 *    - Cannot be zero without a positive quality delta
 */
export function checkMigrationEligibility(
  proposal: MigrationProposal | null | undefined,
  app: Application | null | undefined
): MigrationEligibility {
  if (!proposal) {
    return { isEligible: false, blockReason: 'No proposal available.' };
  }

  if (proposal.approval_status !== 'pending') {
    return { 
      isEligible: false, 
      blockReason: `Proposal is already ${proposal.approval_status}.` 
    };
  }

  if (proposal.decision !== 'migrate') {
    return { 
      isEligible: false, 
      blockReason: proposal.decision_reason || 'Safety policy evaluated to stay on baseline.' 
    };
  }

  const minQuality = app?.minimum_quality_score ?? 90.0;
  const maxRegression = app?.maximum_quality_regression ?? 3.0;
  const candQuality = proposal.candidate_quality ?? 0;
  const baseQuality = proposal.baseline_quality ?? 0;
  const regression = Number((baseQuality - candQuality).toFixed(2));
  const savings = proposal.estimated_monthly_savings;
  const qualityDelta = proposal.quality_delta ?? Number((candQuality - baseQuality).toFixed(2));

  if (candQuality < minQuality) {
    return {
      isEligible: false,
      blockReason: `Candidate quality score (${candQuality}/100) does not meet minimum threshold (${minQuality}/100).`
    };
  }

  if (regression > maxRegression) {
    return {
      isEligible: false,
      blockReason: `Quality regression of ${regression} points exceeds maximum allowed threshold of ${maxRegression} points.`
    };
  }

  if (savings === null || savings === undefined) {
    return {
      isEligible: false,
      blockReason: 'Pricing and token usage data are unmeasured or incomplete.'
    };
  }

  if (savings < 0) {
    return {
      isEligible: false,
      blockReason: `Candidate is more expensive by $${Math.abs(savings).toFixed(2)}/mo. Migration policy forbids cost increases.`
    };
  }

  if (savings === 0 && qualityDelta <= 0) {
    return {
      isEligible: false,
      blockReason: 'Candidate provides no cost savings and no quality improvement.'
    };
  }

  return { isEligible: true };
}
