check "offboarding" {
  assert {
    condition     = local.file_present
    error_message = "${var.onboarding_file} does not exist: this plan removes the app's fragment (offboarding). Expected only when the file was deleted on purpose; its landing zone stays attached until the landing zone's own file is removed."
  }
}

# A Global deployment may process prompts in any Azure region, so production PHI belongs on Data Zone or regional
# deployments. The lab's chat model is Global (the trial has no Data Zone chat quota): a warning, not a refusal
# (lab compromise "PHI apps on Global deployments", ADR-048). scripts/check_onboarding.py warns the same way.
check "phi_on_global_deployment" {
  assert {
    condition     = !local.attach || local.doc.data_classification != "highly_confidential" || length(setintersection(local.doc.models, var.global_model_deployments)) == 0
    error_message = "${var.onboarding_file}: a highly_confidential app calls Global deployment(s) ${join(", ", setintersection(local.doc.models, var.global_model_deployments))}, which may process prompts in any Azure region; production PHI belongs on Data Zone or regional deployments."
  }
}

# Where the environment has the de-identification service, an app that sends patient data and masks it should use it:
# Language finds common personal data, de-identification the 18 HIPAA identifiers (ADR-048). A warning: the app's
# choice, reviewed by Security. scripts/check_onboarding.py warns the same way.
check "phi_masked_with_language" {
  assert {
    condition = (
      !local.attach || !var.deid_enabled || local.doc.data_classification != "highly_confidential" ||
      try(one(module.app[*].data_protection.pii_mode), "off") == "off" || coalesce(local.doc.detector, "language") == "deid"
    )
    error_message = "${var.onboarding_file}: highly_confidential data is checked with the language detector although ${var.environment} has the de-identification service; detector deid finds the 18 HIPAA identifiers."
  }
}
