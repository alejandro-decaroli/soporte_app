import { apiFetch } from '$lib/api';
import type { User } from '$lib/types';

class AuthStore {
	user = $state<User | null>(null);
	loaded = $state(false);

	get isAuthenticated(): boolean {
		return this.user !== null;
	}

	get isStaff(): boolean {
		return this.user?.role === 'it_staff' || this.user?.role === 'admin';
	}

	get isAdmin(): boolean {
		return this.user?.role === 'admin';
	}

	async loadUser(): Promise<void> {
		try {
			this.user = await apiFetch<User>('/api/auth/me');
		} catch {
			this.user = null;
		} finally {
			this.loaded = true;
		}
	}

	async login(email: string, password: string): Promise<User> {
		const res = await apiFetch<{ user: User }>('/api/auth/login', {
			method: 'POST',
			body: JSON.stringify({ email, password })
		});
		this.user = res.user;
		this.loaded = true;
		return res.user;
	}

	async logout(): Promise<void> {
		await apiFetch('/api/auth/logout', { method: 'POST' });
		this.user = null;
	}
}

export const auth = new AuthStore();
