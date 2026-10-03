# A single supported controller and the sole expected resale disk are mandatory.
(.Controllers | length == 1) and
(.Controllers[0] |
 ."Command Status".Status == "Success" and
 ."Command Status".Controller == 0 and
 (."Response Data" |
  (.Basics.Model == "PERC H730 Mini" or .Basics.Model == "PERC H730P Mini") and
  ."Physical Drives" == 1 and (."PD LIST" | length == 1) and
  ((."VD LIST" // []) | type == "array") and
  (."PD LIST"[0] |
   (."EID:Slt" | test("^[0-9]+:[0-9]+$")) and
   (.Model | gsub(" +$"; "") == "ST1200MM0088") and
   .Intf == "SAS" and .Med == "HDD" and
   (.State == "UGood" or .State == "Onln" or .State == "Offln" or .State == "JBOD"))))
