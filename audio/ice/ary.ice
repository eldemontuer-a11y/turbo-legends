# Approximate ARY 1.8T 20V listening test; not a measured engine model
engine "Audi 1.8T 20V ARY - approximation" {
  bore 81mm; stroke 86.4mm; rod 144mm; compression 9.5
  bank "A" { angle 0deg; cylinders 1 2 3 4 }
  crank { throws 0deg 180deg 180deg 0deg; flywheel_inertia 0.11kgm2 }
  firing_order 1 3 4 2
  valvetrain {
    cam intake { lift 8.4mm; duration 240deg; centerline 110deg; valves 3 }
    cam exhaust { lift 9.3mm; duration 236deg; centerline 112deg; valves 2 }
  }
  intake { throttle 60mm; plenum 2L; runner_length 300mm }
  induction turbo { boost 0.8bar; compressor 38mm; inertia 1.8e-5; intercooler 0.75; pipe_volume 4L; bov recirculating }
  fuel { system port; octane 98; lambda_wot 0.85; overrun cut }
  ignition { advance 600rpm 8deg 2500rpm 17deg 4500rpm 23deg 6500rpm 25deg; idle 850rpm; rev_limit 6500rpm }
  exhaust {
    primary 0.25m 35mm
    group "A" { cylinders 1 2 3 4; collector 0.65m 55mm }
    midpipe 1.5m
    resonator { frequency 125Hz; volume 2.5L }
    muffler { volume 10L; length 0.5m }
    tailpipe 0.55m 55mm
  }
  limits { peak_pressure 140bar; boost 1.5bar }
}
vehicle { mass 1400kg; drive awd; gears 3.36 2.09 1.47 1.15 0.93 0.76; final_drive 3.94 }
