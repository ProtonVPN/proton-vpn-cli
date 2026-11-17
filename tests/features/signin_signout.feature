Feature: Sign in and sign out

  Rule: Signed out

    Background:
      Given I am signed out

    Scenario Outline: Sign in with correct credentials
       When I execute protonvpn with args "signin <username>" and I type "<password>"
       Then the exit code is 0
        And stdout is "Successfully signed in as '<username>'"
        And stderr is empty
        And protonvpn with args "info" stdout is "Account: '<username>'"

      @free_user
      Examples: free
        | username             | password             |
        | <free_user_username> | <free_user_password> |

      @plus_user
      Examples: plus
        | username             | password             |
        | <plus_user_username> | <plus_user_password> |

    @plus_user
    Scenario: Sign in with a wrong password
       When I execute protonvpn with args "signin <plus_user_username>" and I type "not-the-password"
       Then the exit code is 1
        And stdout is empty
        And stderr is "Error: Authentication failed. Please check your username and password and try again."
        And protonvpn with args "info" stdout is "Account: 'None'"

  @plus_user
  Rule: Signed in as the plus user

    Background:
      Given I am signed in as "plus_user"

    Scenario: Sign in while already signed in
       When I execute protonvpn with args "signin <plus_user_username>" and I type "<plus_user_password>"
       Then the exit code is 1
        And stdout is empty
        And stderr is "Error: Already signed in, please sign out first before changing accounts."
        And protonvpn with args "info" stdout is "Account: '<plus_user_username>'"

    Scenario: Sign out while disconnected
       When I execute protonvpn with args "signout"
       Then the exit code is 0
        And stdout is "You have been successfully signed out."
        And stderr is empty
        And protonvpn with args "info" stdout is "Account: 'None'"

    Scenario: Sign out while connected
      Given I am connected
       When I execute protonvpn with args "signout"
       Then the exit code is 0
        And stdout is "VPN connection terminated and you've been successfully signed out."
        And stderr is empty
        And protonvpn with args "info" stdout is "Account: 'None'"
