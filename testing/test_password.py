from password import (
    is_strong_password,
    hash_password,
    verify_password,
    change_password
)

def main():
    password = "Secure@123"
    new_password = "NewSecure@456"

    stored_hash = hash_password(password)

    print("Strong password:",
          is_strong_password(password))

    print("Weak password:",
          is_strong_password("password"))

    print("Correct password:",
          verify_password(password, stored_hash))

    print("Incorrect password:",
          verify_password("Wrong@123", stored_hash))

    print("Different salts:",
          stored_hash != hash_password(password))

    updated_hash = change_password(
        password, new_password, stored_hash
    )

    print("Password change:",
          updated_hash is not None)

    print("New password verification:",
          verify_password(new_password, updated_hash))

    print("Old password verification:",
          verify_password(password, updated_hash))

    print("Unauthorized password change:",
          change_password("wrong", new_password, stored_hash)
          is not None)

    print("Weak password change:",
          change_password(password, "weak", stored_hash)
          is not None)

if __name__ == "__main__":
    main()