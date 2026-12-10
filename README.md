# Multimodal Authentication

This is a CE717 Digital Identity and Biometrics project for the Msc Cyber Security from University of Essex that uses a password and a face photo to sign a user in. It runs locally on Windows with Python and Flask. The project was tested with Python 3.13.

## How it works

A user creates an account with a password and five different photos of their face. The system detects one face in each photo, crops it automatically and converts it to a 64 × 64 grayscale image. It uses Local Binary Patterns (LBP) to describe the texture of each face and averages the five descriptors to create a face template.

At sign-in, the system checks the password first. The user then has five minutes to upload one face photo. The system compares it with the stored template using L1 distance. A distance at or below the selected threshold passes the face check.

The password and face checks must both pass. After that, the system reconstructs a secret using two Shamir shares and checks its hash before opening the dashboard.

## Setup on Windows

Open PowerShell in the folder that contains `app.py`. Create and activate a virtual environment, then install the dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

On the first run, prepare the dataset, build the facial model and set up Shamir

```powershell
python .\preprocessing.py
python .\biometrics.py
python .\secret_sharing.py
```

The first step downloads the Labeled Faces in the Wild (LFW) dataset through scikit-learn, so it needs an internet connection. The second step saves the model to `models/face_model.npz`. The third step creates or verifies the two shares and their verification hash in `data/`.

Once these files exist, start the application with:

```powershell
python .\app.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Register and sign in

1. Click **Register**. Choose a username with 3 to 32 letters, digits or underscores
2. Use a password with 8 to 128 characters, including an uppercase letter, a lowercase letter, a digit and a supported special character such as `!` or `@`
3. Upload exactly five different JPG, JPEG or PNG photos of your face. Use clear frontal photos with one person per image. Colour and grayscale photos are supported. The system crops the face for you
4. Sign in with your username and password. Upload one more photo of your face to complete verification. For testing, choose a photo that was kept separate from the five registration photos
5. Use the dashboard to change your password or sign out

The admin menu can reset a user's password. Run `python .\admin.py` once to set up the administrator password, then run it again and sign in as `admin`. The menu also has a **Reset all users** option that deletes every registered account after confirmation.

For an optional LFW demonstration, run `python .\seed_users.py`. It creates demo accounts and writes their initial passwords to `data/demo_users.txt`. Use the images under `data/test/<username>` to try the face step for the matching demo account.

## Run the evaluations

Run these commands from the project folder after preparing the data and the model

```powershell
python -m testing.test_evaluation
python -m testing.test_personal
```

- **LFW evaluation.** The project uses five LFW identities. Each has five enrolment photos, ten validation photos and ten test photos. Validation sets the threshold. The test script uses the reserved test photos to measure genuine and impostor attempts against the LFW templates
- **Personal evaluation.** First register an account with your five enrolment photos. Enter that username and the paths to the genuine and impostor folders when prompted. In my local setup, I used `register_me` for enrolment, `me_genuine` for reserved photos of myself and `impostors` for photos of friends and family. The script also evaluates the LFW test photos against the same personal template. It uses the same threshold for all three groups.

Both scripts print the number of attempts, acceptances and rejections. **FAR** is the proportion of impostor attempts accepted. **FRR** is the proportion of genuine attempts rejected. These rates include attempts where face detection failed

The scripts save two plots each under `results/lfw/` and `results/personal/`:

- `score_distributions.png` shows the distances for photos that reached comparison and marks the threshold
- `decision_outcomes.png` shows all attempts, including photos rejected before comparison

In my reference run, the LFW evaluation gave a FAR of 40% and an FRR of 32%. The personal evaluation accepted 8 of 10 genuine photos, 3 of 10 friends-and-family photos and 16 of 50 LFW impostor photos. These are results for the samples used in this project.

Other checks can be run separately:

```powershell
python -m testing.test_password
python -m testing.test_database
python -m testing.test_authentication
python -m testing.test_biometrics
python -m testing.test_secret_sharing
```

## Main files and outputs

- `app.py`, `templates/` and `static/` contain the Flask application and web interface
- `preprocessing.py` prepares LFW and detects and crops faces
- `biometrics.py` builds the LBP templates and verifies faces
- `password.py`, `database.py`, `authentication.py` and `admin.py` handle passwords, accounts, logging and resets
- `secret_sharing.py` creates and verifies the Shamir configuration
- `testing/` contains the checks, evaluations and plot code
- `data/users.db` stores usernames, salted password hashes and face templates
- `logs/authentication.log` records authentication and account events

## Security and limitations

This simple project uses **HTTP on localhost** for development and demonstration. HTTP sends traffic without encryption. A real deployment should use **HTTPS with TLS**, a production web server and secure session cookies to protect passwords, photos and session data in transit.

Passwords are stored using PBKDF2-HMAC-SHA256 with a random salt for each hash. The face template is stored in SQLite. The two Shamir shares are kept on the same machine for this demonstration. Keep the database, logs, demo credentials and secret files private.

Face verification uses uploaded photos and has no liveness check. Detection and matching can be affected by lighting, pose and image quality. The measured false acceptances are a limitation of the prototype.

Use personal photos only with permission from the people pictured. The test folders used for the personal evaluation are private. Keep enrolment and test photos separate.

## Common problems

- **Model file missing** — run `preprocessing.py` and then `biometrics.py` before starting Flask
- **No face or multiple faces detected** — try a clear frontal photo with one person in the frame
- **Secret reconstruction failed** — run `python .\secret_sharing.py` to check the configuration. If it reports an invalid configuration, move the existing `password_share.txt`, `face_share.txt` and `secret_hash.txt` from `data/` to a private backup and run the script again
- **Biometric enrolment must be updated** — the account was created with a different facial model. Use the matching model or enrol the user again with the current one

## Course material used 

- CE717 Lab 04 — Password-based Authentication System
- CE717 Lecture 06 — Face Recognition and Local Binary Patterns
- Labeled Faces in the Wild (LFW) — accessed through scikit-learn