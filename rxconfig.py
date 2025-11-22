import reflex as rx

config = rx.Config(
    app_name="crudflex",
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
    ]
)