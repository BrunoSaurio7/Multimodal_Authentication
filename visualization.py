import numpy as np
import matplotlib.pyplot as plt

from preprocessing import DATA_DIR, load_samples


def show_samples():
    images, labels = load_samples("enrolment")

    identities = np.unique(labels)

    fig, axes = plt.subplots(
        len(identities), 5, figsize=(9, 9)
    )

    for i, identity in enumerate(identities):
        samples = images[labels == identity][:5]

        for j, sample in enumerate(samples):
            axes[i, j].imshow(
                sample,
                cmap="gray",
                vmin=0,
                vmax=1
            )

            axes[i, j].set_title(identity)
            axes[i, j].axis("off")

    fig.tight_layout()
    fig.savefig(DATA_DIR / "face_examples.png", dpi=150)

    plt.show()


if __name__ == "__main__":
    show_samples()