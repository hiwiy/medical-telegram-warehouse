SELECT
    message_id,
    channel_name,
    CAST(message_date AS TIMESTAMP) AS message_date,
    TRIM(message_text) AS message_text,
    COALESCE(views, 0) AS views,
    COALESCE(forwards, 0) AS forwards,
    has_media,
    image_path,

    LENGTH(COALESCE(message_text, '')) AS message_length,

    CASE
        WHEN image_path IS NOT NULL THEN TRUE
        ELSE FALSE
    END AS has_image

FROM {{ source('raw', 'telegram_messages') }}

WHERE message_text IS NOT NULL