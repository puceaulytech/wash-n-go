CREATE TABLE `bookings` (
	`id` serial AUTO_INCREMENT NOT NULL,
	`machine_id` int NOT NULL,
	`user_id` int NOT NULL,
	`start` datetime NOT NULL,
	`end` datetime NOT NULL,
	CONSTRAINT `bookings_id` PRIMARY KEY(`id`)
);
--> statement-breakpoint
ALTER TABLE `machines` MODIFY COLUMN `laundromat_id` int NOT NULL;