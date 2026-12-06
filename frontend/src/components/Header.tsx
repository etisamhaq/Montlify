import React, { Fragment, useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { Disclosure, Menu, Transition } from '@headlessui/react';
import {
  Bars3Icon,
  XMarkIcon,
  UserCircleIcon,
  SunIcon,
  MoonIcon,
  ChevronDownIcon,
  CpuChipIcon,
  UserGroupIcon,
  ArrowPathIcon,
  ArrowRightOnRectangleIcon,
  GiftIcon,
} from '@heroicons/react/24/outline';
import { useAuthStore } from '../store/authStore';
import { usePermissions } from '../hooks/usePermissions';
import { AppPermission } from '../types/auth';
import { ShieldCheckIcon as AdminIcon } from '@heroicons/react/24/outline';
import { useTheme } from '../contexts/ThemeContext';
import CoinDisplay from './rewards/CoinDisplay';

// Staff links, shown only to users holding a matching permission (UI hint;
// the API enforces access).
const ADMIN_LINKS: { to: string; label: string; anyOf: AppPermission[] }[] = [
  { to: '/admin/users', label: 'Users & roles', anyOf: ['manage_users'] },
  { to: '/admin/audit-log', label: 'Audit log', anyOf: ['view_audit_log'] },
  { to: '/admin/usage', label: 'Usage & costs', anyOf: ['view_usage_analytics'] },
  { to: '/admin/service-requests', label: 'Service requests', anyOf: ['manage_service_requests'] },
];

const solutionItems = [
  {
    name: 'AI Automation Setup',
    description: 'Automate repetitive tasks with AI-powered workflows',
    href: '/solutions/automation',
    icon: CpuChipIcon,
  },
  {
    name: 'Custom AI Agents',
    description: 'Build intelligent agents tailored to your business',
    href: '/solutions/agents',
    icon: UserGroupIcon,
  },
  {
    name: 'Workflow Optimization',
    description: 'Streamline and optimize your existing processes',
    href: '/solutions/optimization',
    icon: ArrowPathIcon,
  },
];

// For signed-in users these marketing pages move into a "More" menu so the
// desktop bar fits (Referrals is already in the account menu). Guests and the
// mobile menu still show every link.
const MORE_WHEN_SIGNED_IN = new Set(['Home', 'Features', 'Solutions', 'Workflows', 'Marketplace', 'Pricing']);
const HIDDEN_IN_BAR_WHEN_SIGNED_IN = new Set(['Referrals']);

const Header: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, isAuthenticated, logout } = useAuthStore();
  const { canAny } = usePermissions();
  const adminLinks = ADMIN_LINKS.filter((l) => canAny(...l.anyOf));
  const { darkMode, toggleDarkMode } = useTheme();
  const [solutionsOpen, setSolutionsOpen] = useState(false);

  const navigation = [
    { name: 'Home', href: '/', auth: false, guestOnly: false },
    { name: 'Features', href: '/features', auth: false, guestOnly: false },
    { name: 'Try Free', href: '/try-tools', auth: false, guestOnly: true },
    { name: 'Solutions', href: '/solutions', auth: false, guestOnly: false, hasDropdown: true },
    { name: 'Workflows', href: '/workflows', auth: false, guestOnly: false },
    { name: 'Marketplace', href: '/marketplace', auth: false, guestOnly: false },
    { name: 'Tools', href: '/tools', auth: true, guestOnly: false },
    { name: 'Agents', href: '/agents', auth: true, guestOnly: false },
    { name: 'Chat', href: '/chat', auth: true, guestOnly: false },
    { name: 'Dashboard', href: '/dashboard', auth: true, guestOnly: false },
    { name: 'Library', href: '/history', auth: true, guestOnly: false },
    { name: 'Referrals', href: '/referrals', auth: true, guestOnly: false },
    { name: 'Community', href: '/community', auth: false, guestOnly: false },
    { name: 'Pricing', href: '/pricing', auth: false, guestOnly: false },
  ];

  const visibleNav = navigation.filter(
    (item) => (!item.auth || isAuthenticated) && !(item.guestOnly && isAuthenticated)
  );
  const barNav = isAuthenticated
    ? visibleNav.filter((item) => !MORE_WHEN_SIGNED_IN.has(item.name) && !HIDDEN_IN_BAR_WHEN_SIGNED_IN.has(item.name))
    : visibleNav;
  const moreNav = isAuthenticated
    ? visibleNav.filter((item) => MORE_WHEN_SIGNED_IN.has(item.name) && !(item as any).hasDropdown)
    : [];
  const isActivePath = (href: string) =>
    href === '/' ? location.pathname === '/' : location.pathname.startsWith(href);
  const moreActive =
    moreNav.some((item) => isActivePath(item.href)) || location.pathname.startsWith('/solutions');

  const handleLogout = async () => {
    await logout();
    navigate('/');
  };

  return (
    <Disclosure
      as="nav"
      className="sticky top-0 z-40 border-b border-gray-200/70 bg-white/80 backdrop-blur-lg supports-[backdrop-filter]:bg-white/70 dark:border-gray-800/70 dark:bg-gray-900/80 dark:supports-[backdrop-filter]:bg-gray-900/70"
    >
      {({ open }) => (
        <>
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="flex h-16 justify-between">
              <div className="flex">
                <Link to="/" className="flex flex-shrink-0 items-center gap-2 group">
                  <img
                    src="/logo.jpg"
                    alt="Montlify"
                    className="h-8 w-8 rounded-lg ring-1 ring-gray-200 transition-transform duration-200 group-hover:scale-105 dark:ring-gray-700"
                  />
                  <span className="text-xl font-bold tracking-tightish text-gray-900 dark:text-white">
                    Montlify
                  </span>
                </Link>
                <div className="hidden xl:ml-8 xl:flex xl:items-center xl:gap-1">
                  {barNav.map((item) => {
                      const isActive = isActivePath(item.href);

                      if ((item as any).hasDropdown) {
                        return (
                          <div
                            key={item.name}
                            className="relative"
                            onMouseEnter={() => setSolutionsOpen(true)}
                            onMouseLeave={() => setSolutionsOpen(false)}
                          >
                            <button
                              className={`inline-flex items-center border-b-2 px-1 pt-1 text-sm font-medium transition-colors h-full ${
                                isActive
                                  ? 'border-primary-500 text-gray-900 dark:text-white'
                                  : 'border-transparent text-gray-500 hover:border-gray-300 hover:text-gray-700 dark:text-gray-300 dark:hover:text-white'
                              }`}
                            >
                              {item.name}
                              <ChevronDownIcon className={`ml-1 h-4 w-4 transition-transform ${solutionsOpen ? 'rotate-180' : ''}`} />
                            </button>
                            <Transition
                              show={solutionsOpen}
                              as={Fragment}
                              enter="transition ease-out duration-200"
                              enterFrom="opacity-0 translate-y-1"
                              enterTo="opacity-100 translate-y-0"
                              leave="transition ease-in duration-150"
                              leaveFrom="opacity-100 translate-y-0"
                              leaveTo="opacity-0 translate-y-1"
                            >
                              <div className="absolute left-1/2 z-20 mt-2 w-80 -translate-x-1/2 rounded-xl bg-white dark:bg-gray-800 shadow-lg ring-1 ring-gray-200 dark:ring-gray-700">
                                <div className="p-2">
                                  {solutionItems.map((si) => (
                                    <Link
                                      key={si.href}
                                      to={si.href}
                                      className="flex items-start gap-3 rounded-lg p-3 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors"
                                      onClick={() => setSolutionsOpen(false)}
                                    >
                                      <si.icon className="h-6 w-6 flex-shrink-0 text-primary-600 dark:text-primary-400 mt-0.5" />
                                      <div>
                                        <p className="text-sm font-semibold text-gray-900 dark:text-white">{si.name}</p>
                                        <p className="mt-0.5 text-xs text-gray-500 dark:text-gray-400">{si.description}</p>
                                      </div>
                                    </Link>
                                  ))}
                                </div>
                              </div>
                            </Transition>
                          </div>
                        );
                      }

                      return (
                        <Link
                          key={item.name}
                          to={item.href}
                          className={`relative inline-flex items-center rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                            isActive
                              ? 'text-primary-700 dark:text-primary-300'
                              : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white'
                          }`}
                        >
                          {item.name}
                          {isActive && (
                            <span className="absolute inset-x-3 -bottom-px h-0.5 rounded-full bg-gradient-to-r from-primary-600 to-accent-600" />
                          )}
                        </Link>
                      );
                    })}
                  {isAuthenticated && moreNav.length > 0 && (
                    <Menu as="div" className="relative">
                      <Menu.Button
                        className={`inline-flex items-center rounded-lg px-3 py-2 text-sm font-medium transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 ${
                          moreActive
                            ? 'text-primary-700 dark:text-primary-300'
                            : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white'
                        }`}
                      >
                        More
                        <ChevronDownIcon className="ml-1 h-4 w-4" aria-hidden="true" />
                      </Menu.Button>
                      <Transition
                        as={Fragment}
                        enter="transition ease-out duration-200"
                        enterFrom="transform opacity-0 scale-95"
                        enterTo="transform opacity-100 scale-100"
                        leave="transition ease-in duration-75"
                        leaveFrom="transform opacity-100 scale-100"
                        leaveTo="transform opacity-0 scale-95"
                      >
                        <Menu.Items className="absolute right-0 z-20 mt-2 w-72 origin-top-right overflow-hidden rounded-2xl border border-gray-200 bg-white py-1.5 shadow-elevated focus:outline-none dark:border-gray-700 dark:bg-gray-800">
                          {moreNav.map((item) => (
                            <Menu.Item key={item.name}>
                              {({ active }) => (
                                <Link
                                  to={item.href}
                                  className={`${active ? 'bg-gray-100 dark:bg-gray-700' : ''} block px-4 py-2.5 text-sm text-gray-700 dark:text-gray-200`}
                                >
                                  {item.name}
                                </Link>
                              )}
                            </Menu.Item>
                          ))}
                          <div className="my-1 border-t border-gray-100 dark:border-gray-700" />
                          <p className="px-4 pb-1 pt-2 text-xs font-semibold uppercase tracking-wide text-gray-400">
                            Solutions
                          </p>
                          {solutionItems.map((si) => (
                            <Menu.Item key={si.href}>
                              {({ active }) => (
                                <Link
                                  to={si.href}
                                  className={`${active ? 'bg-gray-100 dark:bg-gray-700' : ''} flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-700 dark:text-gray-200`}
                                >
                                  <si.icon className="h-5 w-5 flex-shrink-0 text-primary-600 dark:text-primary-400" />
                                  {si.name}
                                </Link>
                              )}
                            </Menu.Item>
                          ))}
                        </Menu.Items>
                      </Transition>
                    </Menu>
                  )}
                </div>
              </div>
              <div className="hidden xl:ml-6 xl:flex xl:items-center xl:gap-2">
                {/* Dark Mode Toggle */}
                <button
                  onClick={toggleDarkMode}
                  className="rounded-lg p-2 text-gray-500 transition-colors hover:bg-gray-100 hover:text-gray-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-white"
                  aria-label="Toggle dark mode"
                >
                  {darkMode ? (
                    <SunIcon className="h-5 w-5" />
                  ) : (
                    <MoonIcon className="h-5 w-5" />
                  )}
                </button>

                {/* Coin Display */}
                <CoinDisplay />

                {isAuthenticated ? (
                  <Menu as="div" className="relative ml-1">
                    <div>
                      <Menu.Button className="flex rounded-full text-sm transition-transform hover:scale-105 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-gray-900">
                        <span className="sr-only">Open user menu</span>
                        {user?.avatar ? (
                          <img
                            className="h-9 w-9 rounded-full ring-2 ring-white dark:ring-gray-800"
                            src={user.avatar}
                            alt={user.first_name}
                          />
                        ) : (
                          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-primary-500 to-accent-600 text-sm font-semibold text-white">
                            {(user?.first_name?.[0] || user?.email?.[0] || 'U').toUpperCase()}
                          </span>
                        )}
                      </Menu.Button>
                    </div>
                    <Transition
                      as={Fragment}
                      enter="transition ease-out duration-200"
                      enterFrom="transform opacity-0 scale-95"
                      enterTo="transform opacity-100 scale-100"
                      leave="transition ease-in duration-75"
                      leaveFrom="transform opacity-100 scale-100"
                      leaveTo="transform opacity-0 scale-95"
                    >
                      <Menu.Items className="absolute right-0 z-10 mt-2 w-56 origin-top-right overflow-hidden rounded-2xl border border-gray-200 bg-white py-1.5 shadow-elevated focus:outline-none dark:border-gray-700 dark:bg-gray-800">
                        <div className="border-b border-gray-100 px-4 py-3 dark:border-gray-700">
                          <p className="truncate text-sm font-semibold text-gray-900 dark:text-white">
                            {user?.first_name} {user?.last_name}
                          </p>
                          <p className="truncate text-xs text-gray-500 dark:text-gray-400">
                            {user?.email}
                          </p>
                        </div>
                        <Menu.Item>
                          {({ active }) => (
                            <Link
                              to="/profile"
                              className={`${
                                active ? 'bg-gray-100 dark:bg-gray-700' : ''
                              } flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-700 dark:text-gray-200`}
                            >
                              <UserCircleIcon className="h-5 w-5 text-gray-400" />
                              Your Profile
                            </Link>
                          )}
                        </Menu.Item>
                        <Menu.Item>
                          {({ active }) => (
                            <Link
                              to="/referrals"
                              className={`${
                                active ? 'bg-gray-100 dark:bg-gray-700' : ''
                              } flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-700 dark:text-gray-200`}
                            >
                              <GiftIcon className="h-5 w-5 text-gray-400" />
                              Refer a Friend
                            </Link>
                          )}
                        </Menu.Item>
                        {adminLinks.length > 0 && (
                          <div className="my-1 border-t border-gray-100 dark:border-gray-700" />
                        )}
                        {adminLinks.map((l) => (
                          <Menu.Item key={l.to}>
                            {({ active }) => (
                              <Link
                                to={l.to}
                                className={`${
                                  active ? 'bg-gray-100 dark:bg-gray-700' : ''
                                } flex items-center gap-2.5 px-4 py-2.5 text-sm text-gray-700 dark:text-gray-200`}
                              >
                                <AdminIcon className="h-5 w-5 text-gray-400" />
                                {l.label}
                              </Link>
                            )}
                          </Menu.Item>
                        ))}
                        <div className="my-1 border-t border-gray-100 dark:border-gray-700" />
                        <Menu.Item>
                          {({ active }) => (
                            <button
                              onClick={handleLogout}
                              className={`${
                                active ? 'bg-gray-100 dark:bg-gray-700' : ''
                              } flex w-full items-center gap-2.5 px-4 py-2.5 text-left text-sm text-gray-700 dark:text-gray-200`}
                            >
                              <ArrowRightOnRectangleIcon className="h-5 w-5 text-gray-400" />
                              Sign out
                            </button>
                          )}
                        </Menu.Item>
                      </Menu.Items>
                    </Transition>
                  </Menu>
                ) : (
                  <div className="flex items-center gap-2">
                    <Link
                      to="/login"
                      className="rounded-lg px-3 py-2 text-sm font-medium text-gray-600 transition-colors hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white"
                    >
                      Sign in
                    </Link>
                    <Link
                      to="/register"
                      className="btn btn-gradient"
                    >
                      Get Started
                    </Link>
                  </div>
                )}
              </div>
              <div className="-mr-2 flex items-center gap-1 xl:hidden">
                <button
                  onClick={toggleDarkMode}
                  className="rounded-lg p-2 text-gray-500 transition-colors hover:bg-gray-100 hover:text-gray-700 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-white"
                  aria-label="Toggle dark mode"
                >
                  {darkMode ? <SunIcon className="h-5 w-5" /> : <MoonIcon className="h-5 w-5" />}
                </button>
                <Disclosure.Button className="inline-flex items-center justify-center rounded-lg p-2 text-gray-500 transition-colors hover:bg-gray-100 hover:text-gray-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 dark:text-gray-400 dark:hover:bg-gray-800">
                  <span className="sr-only">Open main menu</span>
                  {open ? (
                    <XMarkIcon className="block h-6 w-6" aria-hidden="true" />
                  ) : (
                    <Bars3Icon className="block h-6 w-6" aria-hidden="true" />
                  )}
                </Disclosure.Button>
              </div>
            </div>
          </div>

          <Disclosure.Panel className="border-t border-gray-200 bg-white xl:hidden dark:border-gray-800 dark:bg-gray-900">
            <div className="space-y-1 px-3 pb-3 pt-3">
              {navigation
                .filter((item) => (!item.auth || isAuthenticated) && !(item.guestOnly && isAuthenticated))
                .map((item) => {
                  const isActive =
                    item.href === '/'
                      ? location.pathname === '/'
                      : location.pathname.startsWith(item.href);

                  if ((item as any).hasDropdown) {
                    return (
                      <div key={item.name}>
                        <div
                          className={`block border-l-4 py-2 pl-3 pr-4 text-base font-medium ${
                            isActive
                              ? 'border-primary-500 bg-primary-50 text-primary-700 dark:bg-primary-900/20 dark:text-primary-300'
                              : 'border-transparent text-gray-500 dark:text-gray-300'
                          }`}
                        >
                          {item.name}
                        </div>
                        {solutionItems.map((si) => (
                          <Link
                            key={si.href}
                            to={si.href}
                            className="block border-l-4 border-transparent py-2 pl-8 pr-4 text-sm font-medium text-gray-500 hover:border-gray-300 hover:bg-gray-50 hover:text-gray-700 dark:text-gray-400 dark:hover:bg-gray-700 dark:hover:text-white"
                          >
                            {si.name}
                          </Link>
                        ))}
                      </div>
                    );
                  }

                  return (
                    <Disclosure.Button
                      key={item.name}
                      as={Link}
                      to={item.href}
                      className={`block rounded-lg px-3 py-2.5 text-base font-medium transition-colors ${
                        isActive
                          ? 'bg-primary-50 text-primary-700 dark:bg-primary-900/30 dark:text-primary-300'
                          : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white'
                      }`}
                    >
                      {item.name}
                    </Disclosure.Button>
                  );
                })}
            </div>
            <div className="border-t border-gray-200 pb-3 pt-3 dark:border-gray-800">
              {/* Coin Display for Mobile */}
              {isAuthenticated && (
                <div className="px-4 pb-2">
                  <CoinDisplay />
                </div>
              )}
              {isAuthenticated ? (
                <>
                  <div className="flex items-center px-4 py-2">
                    <div className="flex-shrink-0">
                      {user?.avatar ? (
                        <img
                          className="h-10 w-10 rounded-full ring-2 ring-white dark:ring-gray-800"
                          src={user.avatar}
                          alt={user.first_name}
                        />
                      ) : (
                        <span className="flex h-10 w-10 items-center justify-center rounded-full bg-gradient-to-br from-primary-500 to-accent-600 text-base font-semibold text-white">
                          {(user?.first_name?.[0] || user?.email?.[0] || 'U').toUpperCase()}
                        </span>
                      )}
                    </div>
                    <div className="ml-3 min-w-0">
                      <div className="truncate text-base font-medium text-gray-800 dark:text-white">
                        {user?.first_name} {user?.last_name}
                      </div>
                      <div className="truncate text-sm font-medium text-gray-500 dark:text-gray-400">
                        {user?.email}
                      </div>
                    </div>
                  </div>
                  <div className="mt-1 space-y-1 px-3">
                    <Disclosure.Button
                      as={Link}
                      to="/profile"
                      className="flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-base font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white"
                    >
                      <UserCircleIcon className="h-5 w-5 text-gray-400" />
                      Your Profile
                    </Disclosure.Button>
                    <Disclosure.Button
                      as={Link}
                      to="/referrals"
                      className="flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-base font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white"
                    >
                      <GiftIcon className="h-5 w-5 text-gray-400" />
                      Refer a Friend
                    </Disclosure.Button>
                    {adminLinks.map((l) => (
                      <Disclosure.Button
                        key={l.to}
                        as={Link}
                        to={l.to}
                        className="flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-base font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white"
                      >
                        <AdminIcon className="h-5 w-5 text-gray-400" />
                        {l.label}
                      </Disclosure.Button>
                    ))}
                    <button
                      onClick={handleLogout}
                      className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-base font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white"
                    >
                      <ArrowRightOnRectangleIcon className="h-5 w-5 text-gray-400" />
                      Sign out
                    </button>
                  </div>
                </>
              ) : (
                <div className="space-y-2 px-3">
                  <Disclosure.Button
                    as={Link}
                    to="/login"
                    className="block rounded-lg px-3 py-2.5 text-base font-medium text-gray-600 hover:bg-gray-100 hover:text-gray-900 dark:text-gray-300 dark:hover:bg-gray-800 dark:hover:text-white"
                  >
                    Sign in
                  </Disclosure.Button>
                  <Disclosure.Button
                    as={Link}
                    to="/register"
                    className="btn btn-gradient w-full"
                  >
                    Get Started
                  </Disclosure.Button>
                </div>
              )}
            </div>
          </Disclosure.Panel>
        </>
      )}
    </Disclosure>
  );
};

export default Header;
