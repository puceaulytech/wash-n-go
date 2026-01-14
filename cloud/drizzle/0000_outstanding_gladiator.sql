CREATE TABLE `bookings` (
	`id` serial AUTO_INCREMENT NOT NULL,
	`machine_id` bigint unsigned NOT NULL,
	`user_id` bigint unsigned,
	`start` datetime NOT NULL,
	`end` datetime NOT NULL,
	`booking_state` enum('created','ongoing','completed','missed') NOT NULL DEFAULT 'created',
	CONSTRAINT `bookings_id` PRIMARY KEY(`id`)
);
--> statement-breakpoint
CREATE TABLE `laundromats` (
	`id` serial AUTO_INCREMENT NOT NULL,
	`name` varchar(255) NOT NULL,
	`address` varchar(255) NOT NULL,
	`api_key` varchar(255) NOT NULL,
	`fiware_registered` boolean NOT NULL DEFAULT false,
	CONSTRAINT `laundromats_id` PRIMARY KEY(`id`)
);
--> statement-breakpoint
CREATE TABLE `machines` (
	`id` serial AUTO_INCREMENT NOT NULL,
	`machine_type` enum('washing','drying') NOT NULL,
	`laundromat_id` bigint unsigned NOT NULL,
	`cycle_price` decimal(5,2) NOT NULL,
	`fiware_registered` boolean NOT NULL DEFAULT false,
	CONSTRAINT `machines_id` PRIMARY KEY(`id`)
);
--> statement-breakpoint
CREATE TABLE `users` (
	`id` serial AUTO_INCREMENT NOT NULL,
	`name` varchar(255) NOT NULL,
	`email` varchar(255) NOT NULL,
	`is_admin` boolean NOT NULL DEFAULT false,
	`score` tinyint NOT NULL DEFAULT 30,
	CONSTRAINT `users_id` PRIMARY KEY(`id`),
	CONSTRAINT `users_email_unique` UNIQUE(`email`)
);
--> statement-breakpoint
ALTER TABLE `bookings` ADD CONSTRAINT `bookings_machine_id_machines_id_fk` FOREIGN KEY (`machine_id`) REFERENCES `machines`(`id`) ON DELETE cascade ON UPDATE no action;--> statement-breakpoint
ALTER TABLE `bookings` ADD CONSTRAINT `bookings_user_id_users_id_fk` FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE set null ON UPDATE no action;--> statement-breakpoint
ALTER TABLE `machines` ADD CONSTRAINT `machines_laundromat_id_laundromats_id_fk` FOREIGN KEY (`laundromat_id`) REFERENCES `laundromats`(`id`) ON DELETE cascade ON UPDATE no action;