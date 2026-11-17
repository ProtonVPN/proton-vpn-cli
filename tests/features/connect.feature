Feature: Connect

  @plus_user
  Rule: Signed in as the plus user

    Background:
      Given I am signed in as "plus_user"

    Scenario: Connect to the fastest server
       When I execute protonvpn with args "connect"
       Then the exit code is 0
        And stdout is:
        """
        Connected to <server> in <location>.
        Your new IP address is <ip>.
        """
        And stderr is empty
        And nmcli with args "-t -f NAME connection show --active" stdout contains "ProtonVPN <server>"

    Scenario: Disconnect
      Given I am connected
       When I execute protonvpn with args "disconnect"
       Then the exit code is 0
        And stdout is "Disconnected."
        And stderr is empty
        And nmcli with args "-t -f NAME connection show --active" stdout does not contain "ProtonVPN"

    Scenario Outline: Connect to a location
       When I execute protonvpn with args "connect <args>"
       Then the exit code is 0
        And stdout is:
        """
        Connected to <server> in <location>.
        Your new IP address is <ip>.
        """
        And stderr is empty

      Examples:
        | args              | location                |
        | --country SE      | Stockholm, Sweden       |
        | --city Tallinn    | Tallinn, Estonia        |
        | --city 'New York' | New York, United States |

    @slow
    Scenario: Connect through Secure Core
       When I execute protonvpn with args "connect --country austria -sc"
       Then the exit code is 0
        And stdout is:
        """
        Connected to <server> in Vienna, via Switzerland.
        Your new IP address is <ip>.
        """
        And stderr is empty

    @skip
    Scenario: Connect to a Tor server
       When I execute protonvpn with args "connect --tor"
       Then the exit code is 0
        And stdout is:
        """
        Connected to <server> in <location>.
        Your new IP address is <ip>.
        """
        And stderr is empty

  @free_user
  Rule: Signed in as the free user

    Background:
      Given I am signed in as "free_user"

    Scenario: The free user connects to a free server
       When I execute protonvpn with args "connect"
       Then the exit code is 0
        And stdout is:
        """
        Connected to <server> in <location>.
        Your new IP address is <ip>.
        """
        And stderr is empty

    Scenario: The free user can't connect to a random server
       When I execute protonvpn with args "connect --random"
       Then the exit code is 2
        And stdout is empty
        And stderr is:
        """
        Error: Random selection is not available on the free plan. Please use 'protonvpn connect' to connect to available free servers.

        Try 'protonvpn connect --help' for more information.
        """
