<script lang="ts">
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { auth } from '$lib/stores/auth.svelte';
	import { Laptop, LogIn, LogOut, Search, ShieldCheck, TicketPlus, Users, Wrench } from 'lucide-svelte';

	async function handleLogout() {
		await auth.logout();
		await goto('/');
	}

	function isActive(path: string): boolean {
		if (path === '/') return page.url.pathname === '/';
		return page.url.pathname.startsWith(path);
	}
</script>

<header class="border-b border-slate-200 bg-white shadow-xs">
	<div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
		<a href="/" class="flex items-center gap-2.5 text-slate-900">
			<div class="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
				<Wrench class="h-5 w-5" />
			</div>
			<div>
				<span class="block text-base font-bold leading-tight">Soporte TI</span>
				<span class="block text-xs text-slate-500">Mesa de ayuda interna</span>
			</div>
		</a>

		<nav class="flex flex-wrap items-center gap-1.5 text-sm font-medium">
			<a
				href="/"
				class={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 transition ${
					isActive('/') ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'
				}`}
			>
				<TicketPlus class="h-4 w-4" />
				Nuevo Ticket
			</a>

			<a
				href="/seguir"
				class={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 transition ${
					isActive('/seguir') ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'
				}`}
			>
				<Search class="h-4 w-4" />
				Seguir Ticket
			</a>

			{#if auth.isAuthenticated}
				<a
					href="/mis-tickets"
					class={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 transition ${
						isActive('/mis-tickets') ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'
					}`}
				>
					Mis Tickets
				</a>
			{/if}

			{#if auth.isStaff}
				<a
					href="/sistemas"
					class={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 transition ${
						page.url.pathname === '/sistemas' || page.url.pathname.startsWith('/sistemas/tickets')
							? 'bg-indigo-50 text-indigo-700'
							: 'text-slate-600 hover:bg-slate-100'
					}`}
				>
					<ShieldCheck class="h-4 w-4" />
					Sistemas
				</a>
				<a
					href="/sistemas/hardware"
					class={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 transition ${
						isActive('/sistemas/hardware') ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'
					}`}
				>
					<Laptop class="h-4 w-4" />
					Hardware
				</a>
			{/if}

			{#if auth.isAdmin}
				<a
					href="/sistemas/usuarios"
					class={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 transition ${
						isActive('/sistemas/usuarios') ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100'
					}`}
				>
					<Users class="h-4 w-4" />
					Usuarios
				</a>
			{/if}
		</nav>

		<div class="flex items-center gap-3">
			{#if auth.user}
				<div class="hidden text-right sm:block">
					<p class="text-sm font-medium text-slate-800">{auth.user.full_name}</p>
					<p class="text-xs text-slate-500">
						{auth.user.department} ·
						{auth.user.role === 'admin' ? 'Admin TI' : auth.user.role === 'it_staff' ? 'Sistemas' : 'Empleado'}
					</p>
				</div>
				<button
					type="button"
					onclick={handleLogout}
					class="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
				>
					<LogOut class="h-4 w-4" />
					Salir
				</button>
			{:else if auth.loaded}
				<a
					href="/login"
					class="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-1.5 text-sm font-medium text-white transition hover:bg-indigo-700"
				>
					<LogIn class="h-4 w-4" />
					Ingresar
				</a>
			{/if}
		</div>
	</div>
</header>
