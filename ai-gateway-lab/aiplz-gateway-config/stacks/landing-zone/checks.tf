check "offboarding" {
  assert {
    condition     = local.file_present
    error_message = "${var.landing_zone_file} does not exist: this plan removes the landing zone's peerings and DNS link (offboarding). Expected only when the file was deleted on purpose, after every agent of the landing zone was offboarded."
  }
}
