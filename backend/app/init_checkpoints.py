from app.database.checkpoint import checkpoint_store


def main() -> None:
    with checkpoint_store() as saver:
        saver.setup()
    print("Checkpoint tables initialized.")


if __name__ == "__main__":
    main()
