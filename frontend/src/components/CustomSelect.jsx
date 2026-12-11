import React, { useState, useRef, useEffect, useCallback } from 'react';
import { createPortal } from 'react-dom';
import { ChevronDown, Check } from 'lucide-react';

/**
 * CustomSelect - Dropdown personnalisé stylisé Pre2Y avec createPortal et mode compact.
 *
 * Props:
 *  - value: string | number
 *  - onChange: (val: string) => void
 *  - options: Array<{ value: string | number, label: string }> | Array<string>
 *  - placeholder?: string
 *  - disabled?: boolean
 *  - compact?: boolean  // sleek compact mode for table headers / dense toolbars
 *  - className?: string
 *  - style?: React.CSSProperties
 */
export default function CustomSelect({
  value,
  onChange,
  options = [],
  placeholder = 'Sélectionner...',
  disabled = false,
  compact = false,
  iconOnly = false,
  icon = null,
  title = '',
  className = '',
  style = {}
}) {
  const [isOpen, setIsOpen] = useState(false);
  const [dropdownPosition, setDropdownPosition] = useState({ top: 0, left: 0, width: 0, openUpward: false });
  const triggerRef = useRef(null);
  const menuRef = useRef(null);

  // Normaliser les options : [{ value, label }]
  const normalizedOptions = options.map((opt) => {
    if (typeof opt === 'object' && opt !== null) {
      return { value: String(opt.value), label: opt.label !== undefined ? String(opt.label) : String(opt.value) };
    }
    return { value: String(opt), label: String(opt) };
  });

  const selectedOption = normalizedOptions.find(
    (opt) => String(opt.value) === String(value)
  );

  // Calcul dynamique de position via getBoundingClientRect avec flip vers le haut si près du bord bas
  const updatePosition = useCallback(() => {
    if (!triggerRef.current) return;
    const rect = triggerRef.current.getBoundingClientRect();
    const dropdownHeight = 220; // estimation de hauteur max du menu
    const spaceBelow = window.innerHeight - rect.bottom;
    const openUpward = spaceBelow < dropdownHeight && rect.top > dropdownHeight;
    const menuWidth = Math.max(rect.width, compact ? 120 : (iconOnly ? 140 : 160));
    const leftPos = rect.left + menuWidth > window.innerWidth ? Math.max(8, rect.right - menuWidth) : rect.left;

    setDropdownPosition({
      top: openUpward ? rect.top - 6 : rect.bottom + 6,
      left: leftPos,
      width: menuWidth,
      openUpward
    });
  }, [compact, iconOnly]);

  // Recalcul sur scroll / resize quand ouvert
  useEffect(() => {
    if (isOpen) {
      updatePosition();
      const handleScrollResize = () => updatePosition();
      window.addEventListener('scroll', handleScrollResize, true);
      window.addEventListener('resize', handleScrollResize);
      return () => {
        window.removeEventListener('scroll', handleScrollResize, true);
        window.removeEventListener('resize', handleScrollResize);
      };
    }
  }, [isOpen, updatePosition]);

  // Fermer lors d'un clic extérieur (en vérifiant à la fois le déclencheur et le menu portail)
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (
        triggerRef.current &&
        !triggerRef.current.contains(e.target) &&
        menuRef.current &&
        !menuRef.current.contains(e.target)
      ) {
        setIsOpen(false);
      }
    };
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [isOpen]);

  const handleSelect = (optValue) => {
    if (disabled) return;
    onChange(optValue);
    setIsOpen(false);
  };

  const toggleDropdown = () => {
    if (disabled) return;
    if (!isOpen) {
      updatePosition();
    }
    setIsOpen(!isOpen);
  };

  return (
    <div
      className={`relative inline-block text-left ${className}`}
      style={{ minWidth: iconOnly ? 'auto' : (compact ? '110px' : '150px'), ...style }}
    >
      {/* Bouton déclencheur principal */}
      {iconOnly ? (
        <button
          ref={triggerRef}
          type="button"
          disabled={disabled}
          onClick={toggleDropdown}
          title={title || (selectedOption ? selectedOption.label : placeholder)}
          className={`p-2 bg-white hover:bg-slate-50 text-slate-700 hover:text-[#0A2472] border border-[#CBD5E1] rounded-lg transition-all shadow-xs cursor-pointer flex items-center justify-center shrink-0 ${
            disabled ? 'opacity-50 cursor-not-allowed bg-slate-50' : 'cursor-pointer hover:border-[#0A2472]'
          } ${isOpen ? 'border-[#0A2472] text-[#0A2472]' : ''}`}
        >
          {icon || <span className="text-xs font-bold font-mono">{selectedOption ? selectedOption.value.toUpperCase() : 'FR'}</span>}
        </button>
      ) : (
        <button
          ref={triggerRef}
          type="button"
          disabled={disabled}
          onClick={toggleDropdown}
          style={{
            border: '1px solid #CBD5E1',
            background: '#FFFFFF',
            borderRadius: compact ? '6px' : '8px',
            fontFamily: 'var(--font-primary, Montserrat, sans-serif)',
            color: selectedOption ? '#0F172A' : '#94A3B8'
          }}
          className={`w-full flex items-center justify-between transition-all shadow-xs outline-none select-none ${
            compact
              ? 'px-2 py-1 text-[11px] font-medium leading-tight'
              : 'px-3.5 py-2 text-xs font-medium'
          } ${
            disabled
              ? 'opacity-50 cursor-not-allowed bg-slate-50'
              : 'cursor-pointer hover:border-[#0A2472] focus:border-[#0A2472]'
          }`}
        >
          <span className="truncate pr-1.5">
            {selectedOption ? selectedOption.label : placeholder}
          </span>
          <ChevronDown
            size={compact ? 12 : 14}
            className={`shrink-0 text-slate-500 transition-transform duration-150 ${
              isOpen ? 'rotate-180 text-[#0A2472]' : ''
            }`}
          />
        </button>
      )}

      {/* Menu déroulant animé rendu dans document.body via createPortal */}
      {isOpen && !disabled && typeof document !== 'undefined' && createPortal(
        <div
          ref={menuRef}
          style={{
            position: 'fixed',
            top: dropdownPosition.openUpward ? 'auto' : `${dropdownPosition.top}px`,
            bottom: dropdownPosition.openUpward ? `${window.innerHeight - dropdownPosition.top}px` : 'auto',
            left: `${dropdownPosition.left}px`,
            width: `${dropdownPosition.width}px`,
            zIndex: 9999,
            border: '1px solid #CBD5E1',
            borderRadius: compact ? '6px' : '8px',
            boxShadow: '0 10px 25px -5px rgba(15, 23, 42, 0.12), 0 8px 10px -6px rgba(15, 23, 42, 0.06)',
            fontFamily: 'var(--font-primary, Montserrat, sans-serif)',
            transformOrigin: dropdownPosition.openUpward ? 'bottom left' : 'top left'
          }}
          className="max-h-60 overflow-y-auto bg-white py-1 transition-all duration-150 ease-out animate-in fade-in zoom-in-95"
        >
          {normalizedOptions.length === 0 ? (
            <div className={`italic text-slate-400 font-mono ${compact ? 'px-2 py-1.5 text-[10px]' : 'px-3 py-2 text-xs'}`}>
              Aucune option disponible
            </div>
          ) : (
            normalizedOptions.map((opt) => {
              const isSelected = String(opt.value) === String(value);
              return (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => handleSelect(opt.value)}
                  style={
                    isSelected
                      ? { background: '#EFF6FF', color: '#0A2472', fontWeight: 600 }
                      : { color: '#334155' }
                  }
                  className={`w-full flex items-center justify-between text-left cursor-pointer transition-colors duration-100 hover:bg-[#EFF6FF] hover:text-[#0A2472] ${
                    compact
                      ? 'px-2.5 py-1.5 text-[11px]'
                      : 'px-3 py-2 text-xs'
                  }`}
                >
                  <span className="truncate">{opt.label}</span>
                  {isSelected && (
                    <Check size={compact ? 12 : 14} className="shrink-0 text-[#0A2472] ml-1.5" />
                  )}
                </button>
              );
            })
          )}
        </div>,
        document.body
      )}
    </div>
  );
}
