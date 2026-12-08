data "archive_file" "translate" {
  type        = "zip"
  source_dir  = var.source_dir
  output_path = "${path.root}/.build/translate.zip"
  excludes    = ["__pycache__", "test_main.py"]
}

resource "yandex_function" "translate" {
  name               = "${var.name}-translate-review"
  runtime            = "python312"
  entrypoint         = "main.handler"
  memory             = 128
  execution_timeout  = "30"
  service_account_id = var.function_sa_id
  user_hash          = data.archive_file.translate.output_base64sha256

  content {
    zip_filename = data.archive_file.translate.output_path
  }

  environment = {
    DB_HOST          = var.db_host
    DB_NAME          = var.db_name
    DB_USER          = var.db_user
    PROCESSED_BUCKET = var.processed_bucket
    TARGET_LANGUAGE  = "ru"
  }

  secrets {
    id                   = var.secret_id
    version_id           = var.secret_version_id
    key                  = "DB_PASSWORD"
    environment_variable = "DB_PASSWORD"
  }

  connectivity {
    network_id = var.network_id
  }
}

resource "yandex_function_trigger" "review_uploaded" {
  name = "${var.name}-review-uploaded"

  object_storage {
    bucket_id    = var.raw_bucket
    prefix       = "reviews/"
    create       = true
    batch_cutoff = 1
  }

  function {
    id                 = yandex_function.translate.id
    service_account_id = var.trigger_sa_id
    retry_attempts     = 3
    retry_interval     = 10
  }
}
