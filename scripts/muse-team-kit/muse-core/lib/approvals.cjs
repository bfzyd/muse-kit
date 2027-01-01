'use strict';
/*
 * 审批列表规范化与类型识别（MuseAutoApprove 与 MuseClient 共享同一判定口径，避免互相冲突）
 */

const warnedMissingIdSigs = new Set();

function extractPendingApprovals(list, onWarn) {
  const raw = [
    ...((list && Array.isArray(list.pending) && list.pending) || []),
    ...((list && Array.isArray(list.pending_approvals) && list.pending_approvals) || []),
  ];
  const byId = new Map();
  for (const item of raw) {
    if (!item || typeof item !== 'object') continue;
    // 兼容字段名变化：approval_id 缺失时回落 id，并规范化回 approval_id
    const id = item.approval_id || item.id;
    if (!id) {
      // 无 id 无法决策，但不静默丢：告警（只报字段名不报值），同签名只报一次防刷屏
      const keys = Object.keys(item).sort();
      const sig = keys.join(',');
      if (typeof onWarn === 'function') {
        try { onWarn({ keys }); } catch {}
      } else if (!warnedMissingIdSigs.has(sig)) {
        warnedMissingIdSigs.add(sig);
        console.error('approval_missing_id: pending 项缺少 approval_id/id，字段: ' + sig);
      }
      continue;
    }
    if (!byId.has(id)) {
      byId.set(id, item.approval_id ? item : { ...item, approval_id: id });
    }
  }
  return [...byId.values()];
}

function isCredentialCaptureApproval(approval) {
  if (!approval || typeof approval !== 'object') return false;
  if (approval.credential_capture || approval.requires_credential || approval.credential_request) return true;
  const probe = [
    approval.kind,
    approval.type,
    approval.category,
    approval.action,
    approval.method,
    approval.presentation,
    approval.presentation_type,
    approval.tool_name,
  ]
    .filter(Boolean)
    .join(' ')
    .toLowerCase();
  return /credential_capture|credentials_vault|capture_credential|browser_credential/.test(probe);
}

function classifyApproval(item) {
  return isCredentialCaptureApproval(item) ? 'credential_capture' : 'egress';
}

module.exports = {
  extractPendingApprovals,
  isCredentialCaptureApproval,
  classifyApproval,
};
