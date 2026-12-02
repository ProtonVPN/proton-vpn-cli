Feature: Help

  Scenario: The help lists the commands
     When I execute protonvpn with args "--help"
     Then the exit code is 0
      And stderr is empty
      And protonvpn with args "--help" stdout contains "Connect to Proton VPN server."
