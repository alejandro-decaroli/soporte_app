export type UserRole = 'employee' | 'it_staff' | 'admin';
export type TicketStatus = 'pendiente' | 'aprobado' | 'cumplido';
export type TicketPriority = 'baja' | 'media' | 'alta';
export type HardwareStatus = 'disponible' | 'prestado' | 'mantenimiento' | 'baja';

export interface User {
	id: number;
	email: string;
	full_name: string;
	department: string;
	role: UserRole;
	is_active: boolean;
	created_at?: string;
}

export interface TicketCategory {
	id: number;
	slug: string;
	name: string;
	description: string;
	requires_profile: boolean;
	is_active: boolean;
}

export interface TicketComment {
	id: number;
	author_user_id: number | null;
	author_name: string;
	body: string;
	is_internal: boolean;
	created_at: string;
}

export interface Ticket {
	id: number;
	tracking_code: string;
	title: string;
	description: string;
	status: TicketStatus;
	priority: TicketPriority;
	category: TicketCategory;
	requester_user_id: number | null;
	requester_name: string;
	requester_email: string;
	requester_department: string;
	assigned_to_id: number | null;
	assigned_to_name: string | null;
	created_at: string;
	updated_at: string;
	approved_at: string | null;
	fulfilled_at: string | null;
	comments: TicketComment[];
}

export interface TicketPublicTrack {
	tracking_code: string;
	title: string;
	description: string;
	status: TicketStatus;
	priority: TicketPriority;
	category_name: string;
	requester_name: string;
	requester_department: string;
	created_at: string;
	approved_at: string | null;
	fulfilled_at: string | null;
	comments: TicketComment[];
}

export interface HardwareItem {
	id: number;
	asset_tag: string;
	name: string;
	category: string;
	serial_number: string | null;
	status: HardwareStatus;
	notes: string;
	created_at: string;
}

export interface HardwareLoan {
	id: number;
	hardware_item_id: number;
	hardware_asset_tag: string;
	hardware_name: string;
	hardware_category: string;
	ticket_id: number | null;
	ticket_tracking_code: string | null;
	borrower_user_id: number | null;
	borrower_name: string;
	borrower_department: string;
	issued_by_id: number;
	issued_by_name: string;
	loaned_at: string;
	expected_return_at: string | null;
	returned_at: string | null;
	returned_by_id: number | null;
	returned_by_name: string | null;
	return_notes: string;
	is_returned: boolean;
}
