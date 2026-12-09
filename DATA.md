# Project Data

The project uses two sources of face photos: the Labeled Faces in the Wild (LFW) dataset and a small set of personal photos. The LFW dataset can be downloaded using the setup command below. The personal photos are kept private.

## Download and prepare LFW

After installing the dependencies in `README.md`, open PowerShell in the folder that contains `app.py` and run:

```powershell
python .\preprocessing.py
```

This command downloads LFW through scikit-learn and prepares photos for five identities, labelled `user01` to `user05`. It uses a random seed of `42` to split the photos. The prepared folders contain:

- `data/enrolment/` — 5 photos per identity, 25 in total. These are used to build the face templates
- `data/validation/` — 10 photos per identity, 50 in total. These are used to select the matching threshold
- `data/test/` — 10 photos per identity, 50 in total. These are reserved for the final evaluation

The test photos are reserved before checking which photos are usable for enrolment and validation. If face detection fails on a test photo, the evaluation still counts that attempt as a rejection.

To build the model and run the LFW evaluation, use:

```powershell
python .\biometrics.py
python -m testing.test_evaluation
```

Each test photo is compared with its own identity's template and with the other four templates. This gives 50 genuine attempts and 200 impostor attempts.

## Personal photos

I used three folders for the personal evaluation:

- `register_me/` — 5 photos of me used to create my account and face template
- `me_genuine/` — 10 separate photos of me used for genuine attempts
- `impostors/` — 10 photos of friends and family used for impostor attempts

The personal evaluation also uses the 50 LFW test photos as a separate impostor group. It compares all three groups against the same personal template and uses the threshold selected with LFW validation data.

To repeat the personal evaluation with your own photos, register an account with five different JPG, JPEG or PNG photos of your face. Keep a separate folder for your genuine test photos and another for photos of other people who have consented to take part. Then run:

```powershell
python -m testing.test_personal
```

When prompted, enter your registered username and the full paths to both test folders. The script loads the LFW impostor photos automatically from `data/test/`

## Privacy

The submission contains instructions for downloading LFW and aggregate evaluation results. The personal photos, user database and face templates are kept private. Use photos only with the consent of the people pictured and remove the personal data when it is no longer needed for the project.