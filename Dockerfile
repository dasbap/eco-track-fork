FROM php:8.1-apache

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       default-mysql-client libzip-dev unzip zlib1g-dev libicu-dev \
    && docker-php-ext-install pdo pdo_mysql intl \
    && rm -rf /var/lib/apt/lists/*

RUN a2enmod rewrite

WORKDIR /var/www/html
