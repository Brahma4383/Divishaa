-- ============================================================================
-- Divishaa Couture — MySQL schema
-- ============================================================================
-- Reference schema mirroring the Django models in this project
-- (store, cart, accounts, vendors). Not wired into the app — the project
-- currently runs on SQLite via Django's ORM.
--
-- Notes:
--   * The shopping bag and the wishlist live in the session, not the
--     database, so they have no tables here. An optional persistent
--     wishlist table is included at the end, commented out.
--   * `users` stands in for Django's built-in auth_user table.
--   * Engine: InnoDB (required for foreign keys), charset utf8mb4.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS divishaa_couture
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE divishaa_couture;

-- ----------------------------------------------------------------------------
-- 1. users  (equivalent of Django auth_user)
-- ----------------------------------------------------------------------------
CREATE TABLE users (
    id            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    username      VARCHAR(150)    NOT NULL,
    email         VARCHAR(254)    NOT NULL DEFAULT '',
    password      VARCHAR(128)    NOT NULL,             -- hashed, never plain text
    first_name    VARCHAR(150)    NOT NULL DEFAULT '',
    last_name     VARCHAR(150)    NOT NULL DEFAULT '',
    is_active     TINYINT(1)      NOT NULL DEFAULT 1,
    is_staff      TINYINT(1)      NOT NULL DEFAULT 0,   -- can log in to admin
    is_superuser  TINYINT(1)      NOT NULL DEFAULT 0,
    last_login    DATETIME        NULL,
    date_joined   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_users_username (username),
    KEY idx_users_email (email)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 2. profiles  (accounts.Profile — 1:1 with users, holds role + address)
-- ----------------------------------------------------------------------------
CREATE TABLE profiles (
    id                 BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id            BIGINT UNSIGNED NOT NULL,
    role               ENUM('customer', 'vendor') NOT NULL DEFAULT 'customer',
    phone              VARCHAR(30)     NOT NULL DEFAULT '',
    address_line1      VARCHAR(200)    NOT NULL DEFAULT '',
    address_line2      VARCHAR(200)    NOT NULL DEFAULT '',
    city               VARCHAR(100)    NOT NULL DEFAULT '',
    state              VARCHAR(100)    NOT NULL DEFAULT '',
    postal_code        VARCHAR(20)     NOT NULL DEFAULT '',
    country            VARCHAR(100)    NOT NULL DEFAULT 'India',
    avatar             VARCHAR(255)    NULL,            -- file path under media/avatars/
    newsletter_opt_in  TINYINT(1)      NOT NULL DEFAULT 1,
    created_at         DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_profiles_user (user_id),              -- one profile per user
    CONSTRAINT fk_profiles_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 3. vendors  (vendors.Vendor — one shop per user)
-- ----------------------------------------------------------------------------
CREATE TABLE vendors (
    id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id        BIGINT UNSIGNED NOT NULL,
    shop_name      VARCHAR(120)    NOT NULL,
    slug           VARCHAR(140)    NOT NULL,
    tagline        VARCHAR(180)    NOT NULL DEFAULT '',
    description    TEXT            NULL,
    logo           VARCHAR(255)    NULL,                -- media/vendors/<slug>/
    banner         VARCHAR(255)    NULL,
    contact_email  VARCHAR(254)    NOT NULL DEFAULT '',
    phone          VARCHAR(30)     NOT NULL DEFAULT '',
    city           VARCHAR(100)    NOT NULL DEFAULT '',
    state          VARCHAR(100)    NOT NULL DEFAULT '',
    country        VARCHAR(100)    NOT NULL DEFAULT 'India',
    is_approved    TINYINT(1)      NOT NULL DEFAULT 0,  -- staff must approve the shop
    is_active      TINYINT(1)      NOT NULL DEFAULT 1,  -- untick to suspend the shop
    joined_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_vendors_user (user_id),               -- one shop per user
    UNIQUE KEY uq_vendors_shop_name (shop_name),
    UNIQUE KEY uq_vendors_slug (slug),
    KEY idx_vendors_live (is_approved, is_active),      -- storefront visibility check
    CONSTRAINT fk_vendors_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 4. categories  (store.Category — collections such as Evening Wear)
-- ----------------------------------------------------------------------------
CREATE TABLE categories (
    id             BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    name           VARCHAR(100)    NOT NULL,
    slug           VARCHAR(120)    NOT NULL,
    description    TEXT            NULL,
    image          VARCHAR(255)    NULL,                -- media/categories/
    image_url      VARCHAR(500)    NOT NULL DEFAULT '', -- remote fallback image
    display_order  INT UNSIGNED    NOT NULL DEFAULT 0,
    is_active      TINYINT(1)      NOT NULL DEFAULT 1,

    PRIMARY KEY (id),
    UNIQUE KEY uq_categories_name (name),
    UNIQUE KEY uq_categories_slug (slug),
    KEY idx_categories_order (display_order, name)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 5. dresses  (store.Dress — the product)
-- ----------------------------------------------------------------------------
-- A dress is visible on the storefront ("live") only when:
--   is_available = 1 AND vendor.is_approved = 1 AND vendor.is_active = 1
-- ----------------------------------------------------------------------------
CREATE TABLE dresses (
    id                 BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    vendor_id          BIGINT UNSIGNED NULL,            -- shop that owns the product
    category_id        BIGINT UNSIGNED NOT NULL,
    title              VARCHAR(200)    NOT NULL,
    slug               VARCHAR(250)    NOT NULL,
    description        TEXT            NOT NULL,
    short_description  VARCHAR(250)    NOT NULL DEFAULT '',

    base_price         DECIMAL(8,2)    NOT NULL,
    sale_price         DECIMAL(8,2)    NULL,            -- lower than base_price = on sale

    primary_image      VARCHAR(255)    NULL,            -- media/dresses/<shop-slug>/
    image_url          VARCHAR(500)    NOT NULL DEFAULT '',

    fabric             VARCHAR(120)    NOT NULL DEFAULT '',
    care_instructions  TEXT            NULL,

    is_available       TINYINT(1)      NOT NULL DEFAULT 1,  -- vendor published it
    is_featured        TINYINT(1)      NOT NULL DEFAULT 0,
    is_new_arrival     TINYINT(1)      NOT NULL DEFAULT 0,
    created_at         DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_dresses_slug (slug),
    KEY idx_dresses_created (created_at DESC),
    KEY idx_dresses_vendor_created (vendor_id, created_at DESC),
    KEY idx_dresses_category (category_id),
    KEY idx_dresses_available (is_available),
    CONSTRAINT fk_dresses_vendor
        FOREIGN KEY (vendor_id) REFERENCES vendors (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_dresses_category
        FOREIGN KEY (category_id) REFERENCES categories (id)
        ON DELETE CASCADE,
    CONSTRAINT chk_dresses_price CHECK (base_price >= 0),
    CONSTRAINT chk_dresses_sale_price CHECK (sale_price IS NULL OR sale_price >= 0)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 6. dress_variants  (store.DressVariant — size × colour × stock)
-- ----------------------------------------------------------------------------
CREATE TABLE dress_variants (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    dress_id        BIGINT UNSIGNED NOT NULL,
    color_name      VARCHAR(50)     NOT NULL,           -- e.g. Crimson Red
    color_hex       CHAR(7)         NOT NULL DEFAULT '#000000',
    size            ENUM('XS', 'S', 'M', 'L', 'XL') NOT NULL,
    stock_quantity  INT UNSIGNED    NOT NULL DEFAULT 0,
    variant_image   VARCHAR(255)    NULL,               -- media/dresses/<shop>/variants/
    image_url       VARCHAR(500)    NOT NULL DEFAULT '',

    PRIMARY KEY (id),
    UNIQUE KEY uq_variant (dress_id, color_name, size), -- one row per combination
    CONSTRAINT fk_variants_dress
        FOREIGN KEY (dress_id) REFERENCES dresses (id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 7. reviews  (store.Review — one review per user per dress)
-- ----------------------------------------------------------------------------
CREATE TABLE reviews (
    id          BIGINT UNSIGNED  NOT NULL AUTO_INCREMENT,
    dress_id    BIGINT UNSIGNED  NOT NULL,
    user_id     BIGINT UNSIGNED  NOT NULL,
    rating      TINYINT UNSIGNED NOT NULL DEFAULT 5,
    title       VARCHAR(150)     NOT NULL DEFAULT '',
    comment     TEXT             NOT NULL,
    created_at  DATETIME         NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_review_per_user (dress_id, user_id),
    KEY idx_reviews_created (created_at DESC),
    CONSTRAINT fk_reviews_dress
        FOREIGN KEY (dress_id) REFERENCES dresses (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_reviews_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE,
    CONSTRAINT chk_reviews_rating CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 8. newsletter_subscribers  (store.NewsletterSubscriber)
-- ----------------------------------------------------------------------------
CREATE TABLE newsletter_subscribers (
    id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    email       VARCHAR(254)    NOT NULL,
    created_at  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_newsletter_email (email)
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 9. orders  (cart.Order — one checkout, may span several shops)
-- ----------------------------------------------------------------------------
CREATE TABLE orders (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    number          VARCHAR(20)     NOT NULL,           -- e.g. DVC-4A90976F
    user_id         BIGINT UNSIGNED NULL,               -- NULL for guest checkout

    -- contact
    first_name      VARCHAR(60)     NOT NULL,
    last_name       VARCHAR(60)     NOT NULL,
    email           VARCHAR(254)    NOT NULL,
    phone           VARCHAR(30)     NOT NULL,

    -- shipping address (snapshotted at checkout)
    address_line1   VARCHAR(200)    NOT NULL,
    address_line2   VARCHAR(200)    NOT NULL DEFAULT '',
    city            VARCHAR(100)    NOT NULL,
    state           VARCHAR(100)    NOT NULL,
    postal_code     VARCHAR(20)     NOT NULL,
    country         VARCHAR(100)    NOT NULL DEFAULT 'India',
    order_notes     TEXT            NULL,

    -- money (snapshotted so later price changes never alter history)
    subtotal        DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
    shipping_cost   DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
    tax             DECIMAL(10,2)   NOT NULL DEFAULT 0.00,
    total           DECIMAL(10,2)   NOT NULL DEFAULT 0.00,

    payment_method  ENUM('cod', 'card', 'upi') NOT NULL DEFAULT 'cod',
    status          ENUM('pending', 'paid', 'shipped', 'delivered', 'cancelled')
                                    NOT NULL DEFAULT 'pending',

    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP
                                    ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_orders_number (number),
    KEY idx_orders_user (user_id),
    KEY idx_orders_created (created_at DESC),
    KEY idx_orders_status (status),
    CONSTRAINT fk_orders_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE SET NULL                              -- keep orders if the account goes
) ENGINE=InnoDB;

-- ----------------------------------------------------------------------------
-- 10. order_items  (cart.OrderItem — one line, fulfilled per vendor)
-- ----------------------------------------------------------------------------
-- Title, image, price, size and colour are snapshotted so the order history
-- survives catalogue edits and deletions. Each line carries its own vendor
-- and fulfilment status: vendor A can ship while vendor B is still packing.
-- ----------------------------------------------------------------------------
CREATE TABLE order_items (
    id                 BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    order_id           BIGINT UNSIGNED NOT NULL,
    dress_id           BIGINT UNSIGNED NULL,            -- NULL if product later deleted
    vendor_id          BIGINT UNSIGNED NULL,            -- NULL if shop later deleted

    -- snapshot fields
    title              VARCHAR(200)    NOT NULL,
    image_url          VARCHAR(500)    NOT NULL DEFAULT '',
    price              DECIMAL(8,2)    NOT NULL,
    quantity           INT UNSIGNED    NOT NULL DEFAULT 1,
    size               VARCHAR(10)     NOT NULL DEFAULT '',
    color              VARCHAR(50)     NOT NULL DEFAULT '',

    fulfilment_status  ENUM('pending', 'packed', 'shipped', 'delivered', 'cancelled')
                                       NOT NULL DEFAULT 'pending',

    PRIMARY KEY (id),
    KEY idx_items_order (order_id),
    KEY idx_items_vendor_status (vendor_id, fulfilment_status),  -- vendor dashboard
    CONSTRAINT fk_items_order
        FOREIGN KEY (order_id) REFERENCES orders (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_items_dress
        FOREIGN KEY (dress_id) REFERENCES dresses (id)
        ON DELETE SET NULL,
    CONSTRAINT fk_items_vendor
        FOREIGN KEY (vendor_id) REFERENCES vendors (id)
        ON DELETE SET NULL,
    CONSTRAINT chk_items_quantity CHECK (quantity >= 1)
) ENGINE=InnoDB;

-- ============================================================================
-- OPTIONAL: persistent wishlist
-- ============================================================================
-- In the current app the wishlist (like the shopping bag) lives in the
-- session, so it is lost when the session expires. Uncomment this table if
-- you want wishlists saved per account in MySQL instead.
-- ============================================================================
-- CREATE TABLE wishlist_items (
--     id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
--     user_id     BIGINT UNSIGNED NOT NULL,
--     dress_id    BIGINT UNSIGNED NOT NULL,
--     created_at  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
--
--     PRIMARY KEY (id),
--     UNIQUE KEY uq_wishlist (user_id, dress_id),
--     CONSTRAINT fk_wishlist_user
--         FOREIGN KEY (user_id) REFERENCES users (id)
--         ON DELETE CASCADE,
--     CONSTRAINT fk_wishlist_dress
--         FOREIGN KEY (dress_id) REFERENCES dresses (id)
--         ON DELETE CASCADE
-- ) ENGINE=InnoDB;
