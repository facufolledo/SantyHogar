import React from 'react';
import { X, CreditCard } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';

interface Props {
  amount: number;
  isOpen: boolean;
  onClose: () => void;
}

const PAYMENT_METHODS = [
  {
    id: 'visa',
    name: 'Visa',
    logo: 'https://www.mercadopago.com/org-img/MP3/API/logos/visa.gif',
  },
  {
    id: 'master',
    name: 'Mastercard',
    logo: 'https://www.mercadopago.com/org-img/MP3/API/logos/master.gif',
  },
  {
    id: 'naranja',
    name: 'Naranja',
    logo: 'https://www.mercadopago.com/org-img/MP3/API/logos/naranja.gif',
  },
];

const INSTALLMENTS = [1, 3, 6];

function getInstallments(amount: number) {
  return INSTALLMENTS.map((n) => ({
    installments: n,
    installment_amount: Math.ceil((amount / n) * 100) / 100,
    total_amount: amount,
  }));
}

export default function PaymentMethodsModal({ amount, isOpen, onClose }: Props) {
  if (!isOpen) return null;

  const installments = getInstallments(amount);

  return (
    <AnimatePresence>
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
          className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        />

        {/* Modal */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 20 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 20 }}
          className="relative bg-white rounded-2xl shadow-2xl w-full max-w-4xl max-h-[85vh] overflow-hidden"
        >
          {/* Header */}
          <div className="flex items-center justify-between px-6 py-4 border-b border-gray-100">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-primary-100 flex items-center justify-center">
                <CreditCard className="text-primary-600" size={20} />
              </div>
              <div>
                <h2 className="text-xl font-bold text-gray-900">Medios de pago</h2>
                <p className="text-sm text-gray-500">
                  Monto: ${amount.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="w-8 h-8 rounded-full hover:bg-gray-100 flex items-center justify-center transition-colors cursor-pointer"
            >
              <X size={20} className="text-gray-500" />
            </button>
          </div>

          {/* Content */}
          <div className="p-6 overflow-y-auto max-h-[calc(85vh-80px)]">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {PAYMENT_METHODS.map((method) => (
                <div
                  key={method.id}
                  className="border border-gray-200 rounded-xl p-4 hover:border-primary-300 hover:shadow-md transition-all bg-white"
                >
                  {/* Logo y nombre */}
                  <div className="flex items-center gap-3 mb-4 pb-3 border-b border-gray-100">
                    <img
                      src={method.logo}
                      alt={method.name}
                      className="h-8 object-contain"
                      style={{ maxWidth: '64px' }}
                      onError={(e) => { (e.target as HTMLImageElement).style.display = 'none'; }}
                    />
                    <p className="font-bold text-sm text-gray-900">{method.name}</p>
                  </div>

                  {/* Cuotas */}
                  <div className="space-y-2">
                    {installments.map((cost) => (
                      <div
                        key={cost.installments}
                        className="px-3 py-2 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors"
                      >
                        <div className="flex items-baseline justify-between mb-1">
                          <span className="font-semibold text-sm text-gray-900">
                            {cost.installments === 1 ? '1 cuota' : `${cost.installments} cuotas`}
                          </span>
                          <span className="text-xs font-bold px-2 py-0.5 rounded bg-green-100 text-green-700">
                            Sin interés
                          </span>
                        </div>
                        <div className="flex items-baseline justify-between">
                          <span className="text-base font-bold text-gray-900">
                            ${cost.installment_amount.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                          </span>
                          {cost.installments > 1 && (
                            <span className="text-xs text-gray-500">c/u</span>
                          )}
                        </div>
                        <p className="text-xs text-gray-500 mt-1.5 pt-1.5 border-t border-gray-200/80">
                          Total a pagar:{' '}
                          <span className="font-semibold text-gray-800">
                            ${cost.total_amount.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                          </span>
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
