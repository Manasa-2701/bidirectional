import os
import argparse
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Conv1D, BatchNormalization, ReLU, Dropout, Add, GlobalAveragePooling1D, Dense
from tensorflow.keras.utils import to_categorical
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau


def parse_label(fname: str) -> str:
    base = os.path.splitext(fname)[0]
    parts = base.split("__")
    return parts[0] if parts else base


def residual_block(x, filters, kernel, dilation, dropout_rate=0.2):
    y = Conv1D(filters, kernel, padding='causal', dilation_rate=dilation)(x)
    y = BatchNormalization()(y)
    y = ReLU()(y)
    y = Dropout(dropout_rate)(y)
    y = Conv1D(filters, kernel, padding='causal', dilation_rate=dilation)(y)
    y = BatchNormalization()(y)
    if x.shape[-1] != filters:
        x = Conv1D(filters, 1, padding='same')(x)
    out = Add()([x, y])
    out = ReLU()(out)
    return out


def build_tcn(input_shape, num_classes):
    inp = Input(shape=input_shape)
    x = inp
    # Stack of dilated residual blocks
    for filters in [128, 128, 256]:
        for dilation in [1, 2, 4]:
            x = residual_block(x, filters=filters, kernel=3, dilation=dilation, dropout_rate=0.25)
    x = GlobalAveragePooling1D()(x)
    x = Dense(128, activation='relu')(x)
    x = Dropout(0.3)(x)
    out = Dense(num_classes, activation='softmax')(x)
    return Model(inp, out)


def main():
    parser = argparse.ArgumentParser(description='Train a TCN on processed ISL landmark sequences')
    parser.add_argument('--processed', default=os.path.join('.', 'isl video', 'processed'))
    parser.add_argument('--epochs', type=int, default=200)
    parser.add_argument('--batch', type=int, default=16)
    args = parser.parse_args()

    proc_dir = os.path.abspath(args.processed)
    files = [f for f in os.listdir(proc_dir) if f.endswith('.npy') and f != 'labels.npy']
    files.sort()
    if not files:
        raise SystemExit(f'No .npy files in {proc_dir}. Run extract_features.py first.')

    # Labels
    raw_labels = [parse_label(f) for f in files]
    unique_labels = sorted(set(raw_labels))
    label_map = {lbl: i for i, lbl in enumerate(unique_labels)}

    # Load arrays, enforce consistent shape
    seq_len = 30
    X_list, y_idx_list = [], []
    feat_dim = None
    for f, lbl in zip(files, raw_labels):
        arr = np.load(os.path.join(proc_dir, f))
        if arr.ndim != 2:
            continue
        T, D = arr.shape
        feat_dim = feat_dim or D
        if D != feat_dim:
            continue
        if T >= seq_len:
            arr = arr[:seq_len]
        else:
            pad = np.zeros((seq_len - T, D), dtype=arr.dtype)
            arr = np.vstack([arr, pad])
        X_list.append(arr.astype(np.float32))
        y_idx_list.append(label_map[lbl])

    if not X_list:
        raise SystemExit('No valid training samples found.')

    X = np.stack(X_list, axis=0)
    y_idx = np.array(y_idx_list)
    y = to_categorical(y_idx, num_classes=len(unique_labels))

    # Global standardization
    N, T, D = X.shape
    flat = X.reshape(N, T * D)
    mean = flat.mean(axis=0)
    std = flat.std(axis=0) + 1e-6
    flat = (flat - mean) / std
    X = flat.reshape(N, T, D).astype(np.float32)

    X_train, X_val, y_train, y_val, y_idx_train, y_idx_val = train_test_split(
        X, y, y_idx, test_size=0.2, stratify=y_idx
    )

    class_weights = compute_class_weight('balanced', classes=np.arange(len(unique_labels)), y=y_idx_train)
    class_weights = {i: float(w) for i, w in enumerate(class_weights)}

    model = build_tcn((T, D), num_classes=len(unique_labels))
    model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])

    ckpt_path = os.path.join(proc_dir, 'best_tcn_model.h5')
    callbacks = [
        EarlyStopping(monitor='val_accuracy', patience=12, restore_best_weights=True),
        ModelCheckpoint(ckpt_path, monitor='val_accuracy', save_best_only=True, verbose=1),
        ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=6, verbose=1)
    ]

    model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=args.epochs,
        batch_size=args.batch,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1
    )

    # Save artifacts
    model_path = os.path.join(proc_dir, 'tcn_sign_to_text_model.h5')
    labels_path = os.path.join(proc_dir, 'labels.npy')
    scaler_path = os.path.join(proc_dir, 'scaler.npz')
    model.save(model_path)
    np.save(labels_path, np.array(unique_labels))
    np.savez_compressed(scaler_path, mean=mean, std=std, T=T, D=D)
    print(f'[SAVED] model={model_path} best={ckpt_path} labels={labels_path} scaler={scaler_path}')


if __name__ == '__main__':
    main()


